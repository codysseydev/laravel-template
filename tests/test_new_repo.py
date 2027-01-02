"""Dry run: build sample repositories from the template and inspect them. No Docker needed."""
import importlib.util, json, os, re, shutil, subprocess, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_settings  # turns off the background maintenance of Git

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(REPO, "scripts", "new-repo.py")
TEMPLATE = os.path.join(REPO, "template")
EM_DASH = chr(0x2014)
PRIVATE_WORDS = re.compile(r"codyssey|statamic|lemon|zernio|cloudflare", re.I)
TOKEN_RE = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
SYNC_SOURCE_URL = "https://github.com/codysseydev/codyssey-skills"
SYNC_CACHE_PATH = ".cache/codyssey-skills"
SYNC_REPOSITORY = "codysseydev/codyssey-skills"

spec = importlib.util.spec_from_file_location("new_repo", SCRIPT)
new_repo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new_repo)


def make(target, extra=(), name="Sample Product", slug="sample-product"):
    return subprocess.run(
        [sys.executable, SCRIPT, "--name", name, "--slug", slug, "--pitch", "One line.",
         "--target", target, "--date", "2026-11-19", *extra],
        capture_output=True, text=True)


def all_paths(root):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in dirs + files:
            yield os.path.join(base, name)


def file_texts(root):
    for path in all_paths(root):
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as f:
                    yield path, f.read()
            except UnicodeDecodeError:
                continue


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def published_port_entries(compose):
    """Every non-blank, non-comment line inside every `ports:` key of a Compose file, stripped. Plain line scan,
    no YAML parser: it reads a block list, a long-form list and an inline `ports: [..]`, with blank lines,
    comments and `ports :` allowed. It does not resolve anchors, merge keys or `extends`."""
    entries, key_indent = [], None
    for line in compose.splitlines():
        text = line.strip()
        indent = len(line) - len(line.lstrip())
        if key_indent is not None and text and not text.startswith("#") \
                and (indent < key_indent or (indent == key_indent and not text.startswith("-"))):
            key_indent = None
        match = re.match(r"ports\s*:(.*)$", text) if key_indent is None else None
        if match:
            key_indent = indent
            rest = match.group(1).strip()
            if rest and not rest.startswith("#"):
                entries.append(rest)
        elif key_indent is not None and text and not text.startswith("#"):
            entries.append(text)
    return entries


class NewRepoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = os.path.join(self.tmp.name, "sample-product")

    def build(self, extra=("--no-git",)):
        r = make(self.repo, extra)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def test_1_no_tokens_left(self):
        self.build(["--modules", "Orders,Billing", "--no-git"])
        for path in all_paths(self.repo):
            self.assertIsNone(TOKEN_RE.search(os.path.basename(path)), path)
        for path, text in file_texts(self.repo):
            self.assertIsNone(TOKEN_RE.search(text), path)

    def test_2_module_list_has_the_modules(self):
        self.build(["--modules", "Orders,Billing", "--no-git"])
        text = read(os.path.join(self.repo, "modules.php"))
        self.assertIn("'namespace' => 'SampleProduct',", text)
        for module in ("Health", "Orders", "Billing"):
            self.assertIn(f"        '{module}',\n", text)
            folder = os.path.join(self.repo, "SampleProduct", module)
            self.assertTrue(os.path.isfile(os.path.join(folder, f"{module}ServiceProvider.php")), module)
            self.assertTrue(os.path.isfile(os.path.join(folder, f"{module.lower()}-routes.php")), module)
            self.assertTrue(os.path.isdir(os.path.join(folder, "Migrations")), module)
        test = os.path.join(self.repo, "SampleProduct", "Orders", "Tests", "OrdersServiceProviderTest.php")
        self.assertIn("namespace SampleProduct\\Orders\\Tests;", read(test))

    def test_3_default_module_list_is_health_only(self):
        self.build()
        text = read(os.path.join(self.repo, "modules.php"))
        self.assertEqual(re.findall(r"^        '(\w+)',$", text, re.M), ["Health"])

    def test_4_namespace_override(self):
        self.build(["--namespace", "Acme", "--no-git"])
        self.assertTrue(os.path.isdir(os.path.join(self.repo, "Acme", "Health")))
        self.assertIn('"Acme\\\\": "Acme/"', read(os.path.join(self.repo, "composer.json")))

    def test_5_composer_json_valid_with_quotes_in_pitch(self):
        r = make(self.repo, ["--no-git"], name="Quote Co")
        self.assertEqual(r.returncode, 0, r.stderr)
        shutil_target = os.path.join(self.tmp.name, "q")
        r = subprocess.run([sys.executable, SCRIPT, "--name", "Q", "--slug", "q", "--pitch", 'Say "hi" \\ there.',
                            "--target", shutil_target, "--no-git"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        composer = json.loads(read(os.path.join(shutil_target, "composer.json")))
        self.assertEqual(composer["description"], 'Say "hi" \\ there.')
        self.assertEqual(composer["name"], "q/q")

    def test_6_lock_hash_matches_composer_json(self):
        self.build()
        composer = json.loads(read(os.path.join(self.repo, "composer.json")))
        lock = json.loads(read(os.path.join(self.repo, "composer.lock")))
        self.assertEqual(lock["content-hash"], new_repo.content_hash(composer))

    def test_7_recipe_shape(self):
        self.build()
        text = read(os.path.join(self.repo, ".factory", "recipe.yml"))
        lines = text.splitlines()
        self.assertEqual(lines[0], "version: 1")
        section = None
        checks = []
        for line in lines[1:]:
            if re.fullmatch(r"(setup|checks|teardown):", line):
                section = line[:-1]
            elif m := re.fullmatch(r"  - name: ([a-z-]+)", line):
                if section == "checks":
                    checks.append(m.group(1))
            else:
                self.assertRegex(line, r"    run: \S.*", line)
                self.assertIn("-p sample-product-factory -f docker-compose.factory.yml", line)
        self.assertEqual(checks, ["pint", "arkitect", "phpstan", "rector", "tests"])
        factory = read(os.path.join(self.repo, "docker-compose.factory.yml"))
        self.assertNotRegex(factory, r"^\s*(ports|container_name):", "factory compose must not bind ports or name containers")

    def test_7b_factory_compose_provides_app_services(self):
        self.build()
        compose = read(os.path.join(self.repo, "docker-compose.factory.yml"))
        services = set(re.findall(r"^  ([a-z][a-z0-9_-]*):\s*$", compose, re.M))
        env = dict(re.findall(r"^([A-Z_]+)=(\S*)\s*$", read(os.path.join(self.repo, ".env.example")), re.M))
        for key in ("CACHE_STORE", "QUEUE_CONNECTION", "SESSION_DRIVER"):
            if env.get(key) == "redis":
                self.assertIn("redis", services, f"{key}=redis needs a redis service in docker-compose.factory.yml")
        self.assertIn(env["DB_HOST"], services, "DB_HOST must name a factory compose service")
        recipe = read(os.path.join(self.repo, ".factory", "recipe.yml"))
        started = re.search(r"^    run: .* up -d --wait (.+)$", recipe, re.M)
        self.assertIsNotNone(started, "recipe must start services with up -d --wait")
        self.assertEqual(set(started.group(1).split()), services - {"php"})

    def managed_skill_folders(self):
        files = json.loads(read(os.path.join(self.repo, "scripts", "rules-manifest.json")))["skills"]["files"]
        return {name.split("/")[0] for name in files}

    def test_7c_images_workflows_and_readme_name_one_php_version(self):
        images = re.findall(r"^FROM serversideup/php:(\d+\.\d+)-[a-z-]+-(v[\d.]+) AS", read(os.path.join(TEMPLATE, "Dockerfile")), re.M)
        self.assertEqual(len(images), 2)
        self.assertEqual(len(set(images)), 1, images)
        workflows = os.path.join(TEMPLATE, ".github", "workflows")
        for name in os.listdir(workflows):
            self.assertEqual(re.findall(r"""php-version:\s*['"]?([\w.]+)""", read(os.path.join(workflows, name))), [images[0][0]], name)
        readme, dockerfile = read(os.path.join(REPO, "README.md")), read(os.path.join(TEMPLATE, "Dockerfile"))
        self.assertIn(f"new product repository: PHP {images[0][0]}, ", readme)
        self.assertEqual(re.findall(r"workflows run PHP (\d+\.\d+)", readme), [images[0][0]])
        # The phpredis notes may go one day. While they are there, they name the image in use.
        notes = re.findall(r"(\d+\.\d+) images of (?:`serversideup/php` )?(v[\d.]*\d)", readme + dockerfile)
        self.assertLessEqual(set(notes), set(images))

    def test_8_no_private_leftovers(self):
        self.build()
        manifest = json.loads(read(os.path.join(self.repo, "scripts", "rules-manifest.json")))
        self.assertEqual(SYNC_REPOSITORY, manifest["source"]["repository"])
        # The rule copies in .ai/rules are verbatim copies of the public Kanon references, guarded by
        # tests/test_rules_drift.py, and their generated header names the source repo. The synced skill
        # folders are verbatim copies too. The manifest names the source repository once, by `repository`.
        managed = {os.path.join(".claude", "skills", name) for name in self.managed_skill_folders()}

        def exempt(rel):
            return rel.split(os.sep)[0] == ".ai" or any(rel == m or rel.startswith(m + os.sep) for m in managed)

        for path in all_paths(self.repo):
            rel = os.path.relpath(path, self.repo)
            if not exempt(rel):
                self.assertIsNone(PRIVATE_WORDS.search(rel), path)
        for path, text in file_texts(self.repo):
            rel = os.path.relpath(path, self.repo)
            if path.endswith("composer.lock") or exempt(rel):
                continue
            if rel in (os.path.join("scripts", "sync-rules.py"), os.path.join("scripts", "rules-manifest.json")):
                # Narrow exemption: the public Kanon source URL, its cache path and the public repository name.
                text = text.replace(SYNC_SOURCE_URL, "").replace(SYNC_CACHE_PATH, "").replace(SYNC_REPOSITORY, "")
            self.assertIsNone(PRIVATE_WORDS.search(text), path)
        for private in (".env", "auth.json", "patches.lock.json"):
            self.assertFalse(os.path.exists(os.path.join(self.repo, private)), private)

    def test_8b_sync_script_is_the_only_codyssey_mention(self):
        # The shipped script names the public Kanon source repo by URL and cache path. Nothing else.
        self.build()
        text = read(os.path.join(self.repo, "scripts", "sync-rules.py"))
        self.assertIn("https://github.com/codysseydev/codyssey-skills", text)
        stripped = text.replace("https://github.com/codysseydev/codyssey-skills", "").replace(".cache/codyssey-skills", "")
        self.assertNotRegex(stripped, re.compile(r"codyssey", re.I))

    def test_8c_product_carries_third_party_notices_and_no_license(self):
        """The notices cover files that every product contains. The license of a product is its owner's choice."""
        self.build()
        self.assertTrue(os.path.isfile(os.path.join(self.repo, "THIRD_PARTY_NOTICES.md")))
        self.assertFalse(os.path.exists(os.path.join(self.repo, "LICENSE")))

    def test_9_no_em_dash(self):
        self.build()
        # The text files (.ai, .claude, openspec, docs, CLAUDE.md, AGENTS.md) have their own author
        # and carry upstream OpenSpec wording, so they are out of scope here.
        skip = {".ai", ".claude", "openspec", "docs", "CLAUDE.md", "AGENTS.md"}
        for root in (self.repo, TEMPLATE, *(os.path.join(REPO, *folder) for folder in
                                            (("module-template",), ("scripts",), ("kit",), ("tests", "fixtures", "kit")))):
            for path in all_paths(root):
                if os.path.relpath(path, root).split(os.sep)[0] in skip:
                    continue
                self.assertNotIn(EM_DASH, os.path.basename(path), path)
                if os.path.isfile(path):
                    try:
                        text = read(path)
                    except UnicodeDecodeError:
                        continue
                    self.assertNotIn(EM_DASH, text, path)

    def test_10_git_first_commit(self):
        self.build(())
        log = subprocess.run(["git", "log", "--format=%s"], cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(log.stdout.strip(), "Create the Sample Product repo from the Laravel template")

    def test_11_no_git_flag(self):
        self.build()
        self.assertFalse(os.path.exists(os.path.join(self.repo, ".git")))

    def test_12_refuses_non_empty_target(self):
        os.makedirs(self.repo)
        with open(os.path.join(self.repo, "keep.txt"), "w") as f:
            f.write("mine")
        r = make(self.repo)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(os.listdir(self.repo), ["keep.txt"])

    def test_13_bad_input_exits_2(self):
        for extra, kwargs in ((["--modules", "orders"], {}), (["--modules", "Orders,orders"], {}),
                              (["--modules", "Health"], {}), (["--modules", "Framework"], {}),
                              (["--date", "yesterday"], {}), ([], {"slug": "Bad Slug"}),
                              ([], {"name": 'Has "quote"'}), (["--namespace", "Framework"], {})):
            target = os.path.join(self.tmp.name, "bad")
            r = make(target, extra, **kwargs)
            self.assertEqual(r.returncode, 2, (extra, kwargs, r.stderr))
            self.assertFalse(os.path.exists(target), (extra, kwargs))

    def test_14_template_keeps_sibling_paths_out_of_scope(self):
        # The text files are written by another author; the generator must carry them over.
        self.build()
        for rel in ("CLAUDE.md", "AGENTS.md", ".claude", ".ai", "openspec", "docs"):
            self.assertTrue(os.path.exists(os.path.join(self.repo, rel)), rel)

    def test_15_template_gitignore_ignores_worktrees(self):
        self.assertIn("/.claude/worktrees", read(os.path.join(TEMPLATE, ".gitignore")))

    def test_16_generated_repo_runs_slice_completeness(self):
        self.build()
        self.assertTrue(os.path.isfile(os.path.join(self.repo, "tests", "Architecture", "SliceCompletenessTest.php")))
        phpunit = read(os.path.join(self.repo, "phpunit.xml"))
        self.assertRegex(phpunit, r"<directory[^>]*>tests/Architecture</directory>")
        self.assertRegex(phpunit, r"<directory[^>]*>tests/Feature</directory>")
        self.assertTrue(os.path.isfile(os.path.join(self.repo, "tests", "Feature", "ApplicationBootTest.php")))
        scripts = json.loads(read(os.path.join(self.repo, "composer.json")))["scripts"]["test"]
        artisan = [line for line in scripts if "artisan test" in line]
        self.assertTrue(artisan, scripts)
        for line in artisan:
            self.assertNotIn("--testsuite", line)
            self.assertNotIn("--filter", line)

    def fake_source(self):
        """A git repository holding every copy at its source path and a stack-set file for the product's stack.
        The product's manifest is repointed at its commit, so the script accepts it as the pinned checkout."""
        manifest_path = os.path.join(self.repo, "scripts", "rules-manifest.json")
        doc = json.loads(read(manifest_path))
        fake = os.path.join(self.tmp.name, "fake-source")
        files = {}
        for rule in doc["rules"]:
            text = read(os.path.join(self.repo, ".ai", "rules", rule["file"]))
            m = re.match(r"---\npaths:\n(?:  - \"[^\n]*\"\n)+---\n\n", text)
            self.assertIsNotNone(m, rule["file"])
            files[rule["source"]] = text[m.end():]
        for name in doc["skills"]["files"]:
            files["kanon/" + name] = read(os.path.join(self.repo, ".claude", "skills", name))
        folders = sorted({name.split("/")[0] for name in doc["skills"]["files"]})
        files["playbooks/scripts/stack-sets.json"] = json.dumps(
            {"stacks": {doc["skills"]["stack"]: {"skills": folders}}})
        for name, text in files.items():
            dest = os.path.join(fake, name)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run([*git, "init", "--quiet"], cwd=fake, check=True)
        subprocess.run([*git, "add", "-A"], cwd=fake, check=True)
        subprocess.run([*git, "commit", "--quiet", "-m", "pin"], cwd=fake, check=True)
        doc["source"]["commit"] = subprocess.run([*git, "rev-parse", "HEAD"], cwd=fake, check=True,
                                                 capture_output=True, text=True).stdout.strip()
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2)
        return fake

    def run_sync(self, *flags, fake=None, path=None):
        env = {k: v for k, v in os.environ.items() if k != "KANON_SKILLS_DIR"}
        if path is not None:
            env["PATH"] = path
        args = [*flags, "--skills", fake] if fake else list(flags)
        return subprocess.run([sys.executable, os.path.join("scripts", "sync-rules.py"), *args],
                              cwd=self.repo, capture_output=True, text=True, env=env)

    def test_16b_claude_rules_is_a_symlink_to_the_ai_rules(self):
        self.build(())
        link = os.path.join(self.repo, ".claude", "rules")
        self.assertTrue(os.path.islink(link), ".claude/rules is not a symlink")
        self.assertEqual("../.ai/rules", os.readlink(link))
        self.assertTrue(os.path.isdir(link), "the link does not resolve to a folder")
        rule_files = [r["file"] for r in json.loads(read(os.path.join(self.repo, "scripts", "rules-manifest.json")))["rules"]]
        for name in ["index.md", *rule_files]:
            self.assertTrue(os.path.isfile(os.path.join(link, name)), f"the link does not resolve to {name}")
        first = subprocess.run(["git", "rev-list", "--max-parents=0", "HEAD"], cwd=self.repo, capture_output=True, text=True).stdout.split()
        self.assertEqual(1, len(first), first)
        tree = subprocess.run(["git", "ls-tree", first[0], ".claude/rules"], cwd=self.repo, capture_output=True, text=True)
        self.assertTrue(tree.stdout.startswith("120000 "), tree.stdout)

    def test_16c_generated_kanon_files_are_byte_identical_to_the_template(self):
        # sort_imports and token replacement run on every file; they must not touch these three.
        self.build(["--modules", "Orders", "--no-git"])
        for name in ("kanon-phparkitect.php", "kanon-phpstan.neon", "kanon-phpstan-rules.php"):
            with open(os.path.join(TEMPLATE, name), "rb") as f:
                expected = f.read()
            with open(os.path.join(self.repo, name), "rb") as f:
                self.assertEqual(expected, f.read(), name)

    def test_17_product_ships_sync_script_and_manifest(self):
        self.build()
        self.assertTrue(os.path.isfile(os.path.join(self.repo, "scripts", "sync-rules.py")))
        manifest = read(os.path.join(self.repo, "scripts", "rules-manifest.json"))
        self.assertNotIn("{{", manifest)
        doc = json.loads(manifest)
        self.assertEqual("Sample" + "Product", doc["rules"][0]["paths"][0].split("/")[0])
        self.assertRegex(doc["source"]["commit"], r"^[0-9a-f]{40}$")
        self.assertEqual("laravel", doc["skills"]["stack"])

    def test_17b_product_ships_the_kanon_skills_and_kanon_yml(self):
        self.build()
        skills = os.path.join(self.repo, ".claude", "skills")
        for rel in ("laravel-kanon/SKILL.md", "kanon-pr-audit/scripts/findings.mjs", "core-kanon/SKILL.md",
                    "php-kanon/SKILL.md", "preflight/SKILL.md"):
            self.assertTrue(os.path.isfile(os.path.join(skills, rel)), rel)
        self.assertFalse(os.path.exists(os.path.join(skills, "standards-discovery")))
        self.assertFalse(os.path.exists(os.path.join(skills, "laravel-kanon-audit")))
        self.assertEqual({"core-kanon", "kanon-pr-audit", "laravel-kanon", "php-kanon"}, self.managed_skill_folders())
        self.assertRegex(read(os.path.join(self.repo, ".ai", "kanon.yml")), r"(?m)^mode: canon-first$")
        self.assertNotIn("overlay:", read(os.path.join(self.repo, ".ai", "kanon.yml")))

    def test_18_shipped_sync_script_checks_clean_in_a_product_offline(self):
        self.build()
        with tempfile.TemporaryDirectory() as empty:
            run = self.run_sync("--check", path=empty)
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)

    def test_18b_shipped_sync_script_checks_clean_against_a_checkout(self):
        self.build()
        run = self.run_sync("--check", fake=self.fake_source())
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)

    def test_18c_check_names_a_changed_skill_file(self):
        self.build()
        target = os.path.join(self.repo, ".claude", "skills", "laravel-kanon", "SKILL.md")
        with open(target, "a", encoding="utf-8") as f:
            f.write("edited\n")
        run = self.run_sync("--check")
        self.assertEqual(1, run.returncode)
        self.assertIn("laravel-kanon/SKILL.md", run.stderr)

    def test_19_local_rule_survives_sync_in_a_product(self):
        self.build()
        fake = self.fake_source()
        rules = os.path.join(self.repo, ".ai", "rules")
        local = os.path.join(rules, "local-foo.md")
        with open(local, "w", encoding="utf-8", newline="") as f:
            f.write("# Local\n\nProduct decision.\n")
        own = os.path.join(self.repo, ".claude", "skills", "own-skill", "SKILL.md")
        os.makedirs(os.path.dirname(own))
        with open(own, "w", encoding="utf-8", newline="") as f:
            f.write("# Mine\n")
        before = read(local), read(own)
        with open(os.path.join(rules, "architecture.md"), "a", encoding="utf-8") as f:
            f.write("edited\n")
        os.remove(os.path.join(self.repo, ".claude", "skills", "php-kanon", "SKILL.md"))
        self.assertEqual(1, self.run_sync("--check", fake=fake).returncode)
        run = self.run_sync(fake=fake)
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)
        self.assertEqual(before, (read(local), read(own)))
        self.assertNotIn("edited", read(os.path.join(rules, "architecture.md")))
        self.assertTrue(os.path.isfile(os.path.join(self.repo, ".claude", "skills", "php-kanon", "SKILL.md")))
        run = self.run_sync("--check", fake=fake)
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)

    @unittest.skipUnless(shutil.which("node"), "node is not on the PATH")
    def test_19b_kanon_pr_audit_accepts_the_product_files(self):
        self.build()
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        for args in (["init", "--quiet"], ["add", "-A"], ["commit", "--quiet", "-m", "base"]):
            subprocess.run([*git, *args], cwd=self.repo, check=True, capture_output=True)
        head = subprocess.run([*git, "rev-parse", "HEAD"], cwd=self.repo, check=True, capture_output=True,
                              text=True).stdout.strip()
        empty = os.path.join(self.tmp.name, "auditor.jsonl")
        out_json, out_report = os.path.join(self.tmp.name, "findings.json"), os.path.join(self.tmp.name, "report.md")
        open(empty, "w").close()
        skills = os.path.join(".claude", "skills")
        run = subprocess.run(
            ["node", os.path.join(skills, "kanon-pr-audit", "scripts", "findings.mjs"), "--framework", "laravel",
             *[a for name in ("core-kanon", "php-kanon", "laravel-kanon")
               for a in ("--references", os.path.join(skills, name, "references"))],
             "--kanon-yml", os.path.join(".ai", "kanon.yml"), "--families", "none",
             "--base", head, "--head", head, "--repo", ".", "--input", empty,
             "--out-json", out_json, "--out-report", out_report],
            cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)
        self.assertEqual("canon-first", json.loads(read(out_json))["run"]["mode"])

    def test_20_cache_dirs_never_reach_a_product(self):
        # Uses a temp copy of the template tree, so the real template is never touched.
        src = os.path.join(self.tmp.name, "tpl")
        os.makedirs(os.path.join(src, ".cache", "codyssey-skills"))
        os.makedirs(os.path.join(src, "sub", ".cache"))
        for rel in ("keep.txt", os.path.join(".cache", "codyssey-skills", "x.md"), os.path.join("sub", ".cache", "y.md")):
            with open(os.path.join(src, rel), "w", encoding="utf-8") as f:
                f.write("x\n")
        dest = os.path.join(self.tmp.name, "out")
        new_repo.copy_tree(src, dest, {})
        self.assertEqual(["keep.txt", "sub"], sorted(os.listdir(dest)))
        self.assertEqual([], os.listdir(os.path.join(dest, "sub")))
        os.makedirs(os.path.join(dest, ".cache"))
        with open(os.path.join(dest, ".cache", "t.md"), "w", encoding="utf-8") as f:
            f.write("{{PRODUCT_NAME}}\n")
        self.assertEqual([], new_repo.leftover_tokens(dest))

    def test_21_template_gitignore_ignores_cache(self):
        self.assertIn("/.cache", read(os.path.join(TEMPLATE, ".gitignore")).splitlines())

    def test_22_phpstan_paths_and_migrations_are_absolute(self):
        """PHPStan does not resolve paths from a PHP include against the config folder (baseline entries are
        ignored, a run from another directory fails). The generated config must prefix both lists with __DIR__."""
        self.build()
        text = read(os.path.join(self.repo, "phpstan.modules.php"))
        self.assertRegex(text, r"\$absolute = static fn \(array \$relative\): array => array_map\([^\n]*__DIR__\.'/'\.\$path")
        self.assertIn("'paths' => $absolute($paths),", text)
        self.assertIn("'databaseMigrationsPath' => $absolute($migrations),", text)


    def test_23_dev_stack_routes_localhost_and_this_products_host_only(self):
        """The frontend calls the API at http://localhost:8000, so Traefik must match localhost as well as
        <slug>.test. Router and service names carry the slug and the dev Traefik is limited to containers
        carrying this product's label, so products sharing a Docker daemon do not collide."""
        self.build()
        compose = read(os.path.join(self.repo, "docker-compose.dev.yml"))
        slug = "sample-product"
        name = f"laravel-{slug}"
        self.assertIn(f'"traefik.http.routers.{name}.rule=Host(`{slug}.test`) || Host(`localhost`)"', compose)
        self.assertIn(f'"traefik.http.routers.{name}.service={name}"', compose)
        self.assertIn(f'"traefik.http.services.{name}.loadbalancer.server.port=8080"', compose)
        self.assertIn(f'"product.slug={slug}"', compose)
        traefik_labels = re.findall(r'"traefik\.http\.(routers|services)\.([^.]+)\.', compose)
        self.assertEqual({name}, {n for _, n in traefik_labels}, "every router and service name must carry the slug")
        config = read(os.path.join(self.repo, ".infrastructure", "conf", "traefik", "dev", "traefik.yml"))
        self.assertIn(f'    constraints: "Label(`product.slug`, `{slug}`)"\n', config)

    def test_23b_dev_stack_publishes_mysql_redis_and_mailpit_on_localhost_only(self):
        """MySQL (password root), Redis (no password) and Mailpit (no login) are for the developer's own machine,
        so their host ports bind 127.0.0.1. Port 8000 stays published on every interface so that another device which resolves <slug>.test to this machine can open the app."""
        self.build()
        compose = read(os.path.join(self.repo, "docker-compose.dev.yml"))
        expected = ['- "8000:80"', '- "127.0.0.1:8025:8025"', '- "127.0.0.1:${FORWARD_DB_PORT:-3306}:3306"',
                    '- "127.0.0.1:${FORWARD_REDIS_PORT:-6379}:6379"']
        message = ("Every published port in docker-compose.dev.yml is listed here. Bind a new port to 127.0.0.1 "
                   "and add it to this list; only the app port 8000 stays open on every interface.")
        self.assertEqual(expected, published_port_entries(compose), message)
        base = read(os.path.join(self.repo, "docker-compose.yml"))
        self.assertEqual([], published_port_entries(base), "docker-compose.yml publishes no ports; " + message)

    def test_24_cors_config_and_frontend_url_are_generated(self):
        self.build()
        cors = read(os.path.join(self.repo, "config", "cors.php"))
        for line in ("'paths' => ['api/*', 'sanctum/csrf-cookie'],",
                     "'allowed_methods' => ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],",
                     "$frontendUrl = trim((string) env('FRONTEND_URL'));",
                     "'allowed_origins' => $frontendUrl === '' ? [] : [$frontendUrl],",

                     "'allowed_origins_patterns' => [],",
                     "'allowed_headers' => ['Accept', 'Content-Type', 'X-Requested-With', 'X-XSRF-TOKEN'],",
                     "'exposed_headers' => [],",
                     "'max_age' => 600,",
                     "'supports_credentials' => true,"):
            self.assertIn(line, cors)
        # Config files load before the exception handler exists, so a throw there renders as an empty 500.
        self.assertNotIn("throw new", cors)
        provider = read(os.path.join(self.repo, "Framework", "Cors", "CorsServiceProvider.php"))
        self.assertIn("throw new InvalidArgumentException(sprintf(", provider)
        self.assertIn('FRONTEND_URL must be one exact origin such as "http://localhost:3000"', provider)
        self.assertIn("(?::[0-9]{1,5})?$#i'", provider)
        providers = read(os.path.join(self.repo, "bootstrap", "providers.php"))
        self.assertIn("    CorsServiceProvider::class,\n", providers)
        self.assertIn("use Framework\\Cors\\CorsServiceProvider;", providers)
        env = dict(re.findall(r"^([A-Z_]+)=(\S*)\s*$", read(os.path.join(self.repo, ".env.example")), re.M))
        self.assertEqual("http://localhost:3000", env["FRONTEND_URL"])
        phpunit = read(os.path.join(self.repo, "phpunit.xml"))
        self.assertIn('<env name="FRONTEND_URL" value="http://localhost:3999"/>', phpunit)
        for test in ("CorsTest.php", "CorsServiceProviderTest.php"):
            self.assertTrue(os.path.isfile(os.path.join(self.repo, "Framework", "Cors", "Tests", test)), test)
        self.assertIn("FRONTEND_URL", read(os.path.join(REPO, "README.md")))


class RouteNamesTest(unittest.TestCase):
    """HTTP-003 wants {module}.{resource}.{action}. Every route name that the template and its skills show must have
    that form, because products copy them. The rule also allows a single segment for a thin public one-off route;
    the template has none, so this test does not accept one."""

    NAME = re.compile(r"""(?:->name|\broute)\(\s*['"]([^'"]+)['"]|['"]as['"]\s*=>\s*['"]([^'"]+)['"]""")

    def names(self):
        found = []
        for folder in ("template", "module-template", "kit", os.path.join("tests", "fixtures", "kit")):
            for root, dirs, files in os.walk(os.path.join(REPO, folder)):
                dirs[:] = [d for d in dirs if d not in ("vendor", ".cache", "node_modules")]
                for name in files:
                    if name.endswith((".php", ".md")) and not name.startswith("kanon-"):
                        path = os.path.join(root, name)
                        found += [(path, a or b) for a, b in self.NAME.findall(read(path))]
        return found

    def test_every_route_name_shown_has_three_segments(self):
        names = self.names()
        for route_file in ("health-routes.php", "notes-routes.php"):
            self.assertTrue(any(path.endswith(route_file) for path, _ in names), f"the route in {route_file} was not found")
        for path, name in names:
            with self.subTest(path=os.path.relpath(path, REPO), name=name):
                self.assertRegex(name, r"^[a-z][a-z0-9_-]*(\.[a-z][a-z0-9_-]*){2}$")


if __name__ == "__main__":
    unittest.main()
