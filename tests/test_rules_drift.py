"""Rule and skill copies: template/.ai/rules/ and the managed folders of template/.claude/skills/ must match
template/scripts/rules-manifest.json and the pinned Kanon commit.

`template/scripts/sync-rules.py --check` compares every copy with the manifest globs and sha256, offline. One more
test compares every copy with its source file at the pinned commit and re-resolves the stack set. It reads the commit
from KANON_SKILLS_DIR, a git checkout of codysseydev/codyssey-skills, or without it from a shallow fetch into
template/.cache/codyssey-skills. It fails when the commit is missing and skips only when the source repository cannot
be reached. The unit tests build a fake source repository in a temp directory and need no network.
    python3 -m unittest tests.test_rules_drift -v
    KANON_SKILLS_DIR=/path/to/codyssey-skills python3 -m unittest tests.test_rules_drift -v"""
import contextlib, importlib.util, io, json, os, re, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_settings  # turns off the background maintenance of Git

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(REPO, "template", "scripts", "sync-rules.py")
MANIFEST = os.path.join(REPO, "template", "scripts", "rules-manifest.json")
INDEX = os.path.join(REPO, "template", ".ai", "rules", "index.md")

spec = importlib.util.spec_from_file_location("sync_rules", SCRIPT)
sync_rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_rules)


def manifest():
    with open(MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def offline_env(**extra):
    env = {k: v for k, v in os.environ.items() if k != "KANON_SKILLS_DIR"}
    env.update(extra)
    return env


def source_checkout(case, commit):
    """A checkout that has the pinned commit: KANON_SKILLS_DIR when it is set, else the shallow-fetch cache of
    sync-rules.py. Skips `case` only when the source repository cannot be reached; a missing commit fails it."""
    given = os.environ.get("KANON_SKILLS_DIR")
    if given:
        if not sync_rules.has_commit(given, commit):
            case.fail(f"{given} does not have the pinned commit {commit}. Fetch it there, or unset KANON_SKILLS_DIR.")
        return os.path.abspath(given)
    cache = sync_rules.CACHE
    if not (os.path.isdir(os.path.join(cache, ".git")) and sync_rules.has_commit(cache, commit)):
        try:
            sync_rules.fetch(commit)
        except subprocess.CalledProcessError as e:
            reached = subprocess.run(["git", "ls-remote", sync_rules.SKILLS_URL, "HEAD"], capture_output=True).returncode == 0
            if not reached:
                case.skipTest(f"{sync_rules.SKILLS_URL} cannot be reached, so the copies were not compared with the source")
            case.fail(f"cannot fetch the pinned commit {commit} from {sync_rules.SKILLS_URL}: "
                      f"{e.stderr.decode('utf-8', 'replace').strip()}")
    return cache


class RulesDriftTest(unittest.TestCase):
    def test_manifest_shape(self):
        doc = manifest()
        self.assertEqual("codysseydev/codyssey-skills", doc["source"]["repository"])
        self.assertRegex(doc["source"]["commit"], r"^[0-9a-f]{40}$")
        files = [r["file"] for r in doc["rules"]]
        self.assertEqual(len(files), len(set(files)), "manifest lists a file twice")
        for rule in doc["rules"]:
            self.assertRegex(rule["sha256"], r"^[0-9a-f]{64}$", rule["file"])
            self.assertTrue(rule["source"].startswith("kanon/"), rule["file"])
            self.assertTrue(rule["paths"], rule["file"])

    def test_skills_section_shape(self):
        skills = manifest()["skills"]
        self.assertEqual(["files", "stack"], sorted(skills))
        self.assertEqual("laravel", skills["stack"])
        self.assertEqual(sorted(skills["files"]), list(skills["files"]), "files are not sorted")
        for name, digest in skills["files"].items():
            self.assertRegex(digest, r"^[0-9a-f]{64}$", name)

    def test_the_laravel_set_without_tests_and_standards_discovery(self):
        files = manifest()["skills"]["files"]
        self.assertEqual({"core-kanon", "kanon-pr-audit", "laravel-kanon", "php-kanon"}, {f.split("/")[0] for f in files})
        self.assertIn("kanon-pr-audit/scripts/findings.mjs", files)
        self.assertIn("laravel-kanon/SKILL.md", files)
        for name in files:
            self.assertNotIn("/fixtures/", name)
            self.assertFalse(name.endswith(".test.mjs"), name)

    def test_copies_match_the_manifest(self):
        run = subprocess.run([sys.executable, SCRIPT, "--check"], capture_output=True, text=True, env=offline_env())
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)

    def test_check_needs_no_git_and_so_no_network(self):
        with tempfile.TemporaryDirectory() as empty:
            run = subprocess.run([sys.executable, SCRIPT, "--check"], capture_output=True, text=True,
                                 env=offline_env(PATH=empty))
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)

    def test_copies_equal_the_source_at_the_pinned_commit(self):
        repo = source_checkout(self, manifest()["source"]["commit"])
        self.assertEqual([], sync_rules.source_problems(repo))

    def test_index_has_one_row_per_manifest_entry(self):
        files = [r["file"] for r in manifest()["rules"]]
        with open(INDEX, encoding="utf-8") as f:
            rows = re.findall(r"\| \.ai/rules/([^ |]+) \|", f.read())
        self.assertEqual(sorted(files), sorted(rows), "index.md rows and manifest entries differ")
        self.assertEqual(len(rows), len(set(rows)), "index.md lists a rule file twice")


SETS = {
    "exclude": {"dirs": ["tests", "fixtures"], "suffixes": [".test.mjs"]},
    "stacks": {
        "base": {"skills": ["core-kanon"]},
        "laravel": {"extends": "base", "skills": ["laravel-kanon", "kanon-pr-audit"], "siblings": ["php-kanon"]},
    },
}
SOURCE_FILES = {
    "kanon/laravel-kanon/SKILL.md": "# Laravel\r\n",
    "kanon/laravel-kanon/references/a.md": "# A\r\n\nBody A.\n",
    "kanon/laravel-kanon/references/b.md": "# B\n\nBody B.\n",
    "kanon/kanon-pr-audit/SKILL.md": "# Audit\n",
    "kanon/kanon-pr-audit/scripts/findings.mjs": "export {};\n",
    "kanon/kanon-pr-audit/scripts/findings.test.mjs": "test\n",
    "kanon/kanon-pr-audit/scripts/fixtures/plain-php/composer.json": "{}\n",
    "kanon/kanon-pr-audit/tests/t.md": "t\n",
    "kanon/core-kanon/SKILL.md": "# Core\n",
    "kanon/php-kanon/SKILL.md": "# PHP\n",
    "kanon/php-kanon/references/php-core.md": "# PHP core\n",
    "kanon/other-kanon/SKILL.md": "# Not in the set\n",
}
SET_FILES = ["core-kanon/SKILL.md", "kanon-pr-audit/SKILL.md", "kanon-pr-audit/scripts/findings.mjs",
             "laravel-kanon/SKILL.md", "laravel-kanon/references/a.md", "laravel-kanon/references/b.md",
             "php-kanon/SKILL.md", "php-kanon/references/php-core.md"]


class SyncRulesTest(unittest.TestCase):
    """Runs the script's functions against a fake source repository."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.src = os.path.join(self.tmp.name, "src")
        self.rules = os.path.join(self.tmp.name, "rules")
        self.skills = os.path.join(self.tmp.name, "skills")
        self.manifest_path = os.path.join(self.tmp.name, "manifest.json")
        os.makedirs(self.src)
        os.makedirs(self.rules)
        self.write(self.rules, "index.md", "# Index\n")
        self.git("init", "--quiet")
        self.write(self.src, "playbooks/scripts/stack-sets.json", json.dumps(SETS))
        for name, text in SOURCE_FILES.items():
            self.write(self.src, name, text)
        self.first = self.commit("first")
        self.save_manifest({"source": {"repository": "owner/source", "commit": self.first}, "rules": [
            {"file": "a.md", "source": "kanon/laravel-kanon/references/a.md", "paths": ["{{PRODUCT_NAMESPACE}}/**", "Framework/**"]},
            {"file": "b.md", "source": "kanon/laravel-kanon/references/b.md", "paths": ["tests/**"]},
        ], "skills": {"stack": "laravel"}})
        self.write(self.skills, "unmanaged/SKILL.md", "# The product's own\n")
        _, problems = self.update(self.first)
        self.assertEqual([], problems)

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
             "-c", "core.autocrlf=false", *args],
            cwd=self.src, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def write(self, root, name, text):
        path = os.path.join(root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def read(self, root, name):
        with open(os.path.join(root, name), "rb") as f:
            return f.read()

    def save_manifest(self, doc):
        with open(self.manifest_path, "w", encoding="utf-8") as f:
            json.dump(doc, f)

    def tree(self, root):
        return {os.path.relpath(os.path.join(b, n), root): self.read(b, n)
                for b, _, names in os.walk(root) for n in names}

    def snapshot(self):
        return self.read(self.tmp.name, "manifest.json"), self.tree(self.rules), self.tree(self.skills)

    def doc(self):
        return sync_rules.load_manifest(self.manifest_path)

    def check(self, doc=None):
        return sync_rules.check(self.rules, self.skills, self.doc() if doc is None else doc)

    def update(self, commit):
        return sync_rules.sync(self.src, commit, self.rules, self.skills, self.manifest_path, update=True)

    def restore(self):
        return sync_rules.sync(self.src, self.first, self.rules, self.skills, self.manifest_path)

    def source_problems(self):
        return sync_rules.source_problems(self.src, self.rules, self.skills, self.doc())

    def move_source(self, **changes):
        for name, text in changes.items():
            self.write(self.src, name, text)
        return self.commit("second")

    def set_sets(self, sets):
        return self.move_source(**{"playbooks/scripts/stack-sets.json": json.dumps(sets)})

    # rules

    def test_clean(self):
        self.assertEqual([], self.check())
        self.assertEqual([], self.source_problems())

    def test_copy_is_the_header_plus_the_source_bytes(self):
        self.assertEqual(b'---\npaths:\n  - "{{PRODUCT_NAMESPACE}}/**"\n  - "Framework/**"\n---\n\n# A\r\n\nBody A.\n',
                         self.read(self.rules, "a.md"))

    def test_missing_copy(self):
        os.remove(os.path.join(self.rules, "b.md"))
        self.assertEqual(["b.md: missing"], self.check())

    def test_changed_body(self):
        with open(os.path.join(self.rules, "a.md"), "ab") as f:
            f.write(b"edit\n")
        self.assertEqual(["a.md: differs from the manifest sha256"], self.check())

    def test_changed_globs(self):
        doc = self.doc()
        doc["rules"][1]["paths"] = ["tests/**", "database/**"]
        self.assertEqual(["b.md: paths header differs from the manifest paths"], self.check(doc))

    def test_stray_file(self):
        self.write(self.rules, "extra.md", "# Extra\n")
        self.assertEqual(["extra.md: in .ai/rules/ but not in the manifest"], self.check())

    def test_local_rule_is_ignored_and_survives_sync_byte_identical(self):
        self.write(self.rules, "local-foo.md", "# Local\r\n\nProduct decision.\n")
        os.remove(os.path.join(self.rules, "a.md"))
        _, problems = self.restore()
        self.assertEqual([], problems)
        self.assertEqual(b"# Local\r\n\nProduct decision.\n", self.read(self.rules, "local-foo.md"))
        self.assertEqual([], self.check())

    def test_check_writes_nothing(self):
        self.write(self.rules, "a.md", "edited\n")
        os.remove(os.path.join(self.rules, "b.md"))
        os.remove(os.path.join(self.skills, "core-kanon", "SKILL.md"))
        before = self.snapshot()
        self.assertEqual(3, len(self.check()))
        self.source_problems()
        self.assertEqual(before, self.snapshot())

    def test_sync_repairs_from_the_pinned_commit_after_the_source_moved(self):
        want = self.snapshot()
        self.move_source(**{"kanon/laravel-kanon/references/a.md": "# A\n\nNew body.\n"})
        self.write(self.src, "kanon/laravel-kanon/references/b.md", "# Uncommitted\n")
        self.write(self.rules, "a.md", "edited\n")
        os.remove(os.path.join(self.rules, "b.md"))
        self.write(self.skills, "laravel-kanon/SKILL.md", "edited\n")
        os.remove(os.path.join(self.skills, "php-kanon", "SKILL.md"))
        notes, problems = self.restore()
        self.assertEqual([], problems)
        self.assertEqual(["updated a.md", "updated b.md", "updated laravel-kanon/SKILL.md",
                          "updated php-kanon/SKILL.md"], sorted(notes))
        self.assertEqual(want, self.snapshot())

    def test_sync_refuses_a_source_that_does_not_hash_as_recorded(self):
        doc = self.doc()
        doc["rules"][0]["sha256"] = "0" * 64
        doc["skills"]["files"]["core-kanon/SKILL.md"] = "0" * 64
        self.save_manifest(doc)
        self.write(self.rules, "a.md", "edited\n")
        self.write(self.skills, "core-kanon/SKILL.md", "edited\n")
        _, problems = self.restore()
        self.assertEqual(2, len(problems))
        for p in problems:
            self.assertIn("does not match the manifest sha256", p)
        self.assertEqual(b"edited\n", self.read(self.rules, "a.md"))
        self.assertEqual(b"edited\n", self.read(self.skills, "core-kanon/SKILL.md"))

    def test_update_moves_the_pin_and_hashes(self):
        old = self.doc()
        second = self.move_source(**{"kanon/laravel-kanon/references/a.md": "# A\n\nNew body.\n",
                                     "kanon/php-kanon/SKILL.md": "# PHP 2\n"})
        _, problems = self.update(second)
        self.assertEqual([], problems)
        new = self.doc()
        self.assertEqual({"repository": "owner/source", "commit": second}, new["source"])
        self.assertNotEqual(old["rules"][0]["sha256"], new["rules"][0]["sha256"])
        self.assertEqual(old["rules"][1], new["rules"][1])
        self.assertEqual(old["rules"][0]["paths"], new["rules"][0]["paths"])
        self.assertTrue(self.read(self.rules, "a.md").endswith(b"New body.\n"))
        self.assertEqual(b"# PHP 2\n", self.read(self.skills, "php-kanon/SKILL.md"))
        self.assertNotEqual(old["skills"]["files"]["php-kanon/SKILL.md"], new["skills"]["files"]["php-kanon/SKILL.md"])
        self.assertEqual([], self.check())

    def test_update_is_idempotent(self):
        before = self.snapshot()
        notes, problems = self.update(self.first)
        self.assertEqual(([], []), (notes, problems))
        self.assertEqual(before, self.snapshot())

    def test_update_with_a_missing_source_changes_nothing(self):
        self.git("rm", "--quiet", "kanon/laravel-kanon/references/b.md")
        second = self.commit("second")
        before = self.snapshot()
        notes, problems = self.update(second)
        self.assertEqual([], notes)
        self.assertEqual([f"b.md: source kanon/laravel-kanon/references/b.md not found at {second[:12]}"], problems)
        self.assertEqual(before, self.snapshot())

    def test_checkout_without_the_pinned_commit_is_a_clear_failure(self):
        stderr = io.StringIO()
        with mock.patch.object(sync_rules, "load_manifest", return_value={
                "source": {"repository": "owner/source", "commit": "0" * 40}, "rules": []}), \
                contextlib.redirect_stderr(stderr):
            self.assertEqual(1, sync_rules.main(["--skills", self.src]))
        self.assertIn("has the pinned commit " + "0" * 40, stderr.getvalue())

    def run_check(self, *args):
        doc = {"source": {"repository": "owner/source", "commit": "a" * 40},
               "rules": [{"file": "a.md"}, {"file": "b.md"}], "skills": {"files": {"x/SKILL.md": "h"}}}
        out = io.StringIO()
        with mock.patch.object(sync_rules, "load_manifest", return_value=doc), \
                mock.patch.object(sync_rules, "check", return_value=[]), \
                mock.patch.object(sync_rules, "source_problems", return_value=[]), \
                mock.patch.object(sync_rules, "has_commit", return_value=True), \
                mock.patch.dict(os.environ, {k: v for k, v in os.environ.items() if k != "KANON_SKILLS_DIR"}, clear=True), \
                contextlib.redirect_stdout(out):
            self.assertEqual(0, sync_rules.main(["--check", *args]))
        return out.getvalue().strip()

    def test_offline_check_says_it_compared_with_the_manifest_only(self):
        self.assertEqual("2 rule copies and 1 skill files match the manifest, pinned at owner/source " + "a" * 12 + ".",
                         self.run_check())

    def test_check_with_a_checkout_says_it_compared_with_the_source(self):
        self.assertEqual("2 rule copies and 1 skill files match owner/source at " + "a" * 12 + ".",
                         self.run_check("--skills", self.src))

    # the source of the drift comparison

    def outcome(self, commit, url=None, given=None):
        """What source_checkout does, as text: a skip raised inside a test would skip that test instead of failing it."""
        env = {k: v for k, v in os.environ.items() if k != "KANON_SKILLS_DIR"}
        if given:
            env["KANON_SKILLS_DIR"] = given
        with mock.patch.object(sync_rules, "SKILLS_URL", url or self.src), \
                mock.patch.object(sync_rules, "CACHE", os.path.join(self.tmp.name, "cache")), \
                mock.patch.dict(os.environ, env, clear=True):
            try:
                return "found " + source_checkout(self, commit)
            except unittest.SkipTest as e:
                return f"skipped {e}"
            except self.failureException as e:
                return f"failed {e}"

    def test_a_commit_the_source_does_not_have_fails(self):
        self.assertRegex(self.outcome("0" * 40), "^failed .*" + "0" * 40)

    def test_a_checkout_without_the_commit_fails(self):
        self.assertRegex(self.outcome("0" * 40, given=self.src), "^failed .*" + "0" * 40)

    def test_an_unreachable_source_skips(self):
        self.assertRegex(self.outcome(self.first, url=os.path.join(self.tmp.name, "nowhere")), "^skipped .*cannot be reached")

    def test_the_commit_is_fetched_when_no_checkout_is_given(self):
        cache = os.path.join(self.tmp.name, "cache")
        self.assertEqual("found " + cache, self.outcome(self.first))
        self.assertTrue(sync_rules.has_commit(cache, self.first))

    # skills

    def test_the_set_is_resolved_from_the_stack_set_file(self):
        files = self.doc()["skills"]["files"]
        self.assertEqual(SET_FILES, list(files))
        for name in SET_FILES:
            self.assertEqual(SOURCE_FILES["kanon/" + name].encode(), self.read(self.skills, name), name)
            self.assertEqual(sync_rules.sha256(SOURCE_FILES["kanon/" + name].encode()), files[name])

    def test_excluded_dirs_suffixes_and_other_skills_are_not_copied(self):
        copied = set(self.tree(self.skills))
        self.assertFalse([n for n in copied if "/tests/" in n or "/fixtures/" in n or n.endswith(".test.mjs")])
        self.assertNotIn(os.path.join("other-kanon", "SKILL.md"), copied)

    def test_missing_skill_file(self):
        os.remove(os.path.join(self.skills, "kanon-pr-audit", "scripts", "findings.mjs"))
        self.assertEqual(["kanon-pr-audit/scripts/findings.mjs: missing"], self.check())

    def test_changed_skill_file(self):
        with open(os.path.join(self.skills, "laravel-kanon", "references", "a.md"), "ab") as f:
            f.write(b"edit\n")
        self.assertEqual(["laravel-kanon/references/a.md: differs from the manifest sha256"], self.check())

    def test_stray_skill_file_in_a_managed_folder(self):
        self.write(self.skills, "core-kanon/notes.md", "mine\n")
        self.assertEqual(["core-kanon/notes.md: in .claude/skills/ but not in the manifest"], self.check())

    def test_an_unmanaged_skill_is_not_a_stray_and_survives_every_mode(self):
        self.assertEqual([], self.check())
        mine = self.read(self.skills, "unmanaged/SKILL.md")
        os.remove(os.path.join(self.skills, "php-kanon", "SKILL.md"))
        self.assertEqual([], self.restore()[1])
        self.assertEqual([], self.update(self.move_source(**{"kanon/core-kanon/SKILL.md": "# Core 2\n"}))[1])
        self.assertEqual(mine, self.read(self.skills, "unmanaged/SKILL.md"))
        self.assertEqual([], self.check())

    def test_skill_changed_in_the_source_shows_with_a_checkout(self):
        self.write(self.skills, "core-kanon/SKILL.md", "edited\n")
        doc = self.doc()
        doc["skills"]["files"]["core-kanon/SKILL.md"] = sync_rules.sha256(b"edited\n")
        self.assertEqual([], self.check(doc))
        self.save_manifest(doc)
        self.assertEqual([f"core-kanon/SKILL.md: differs from kanon/core-kanon/SKILL.md at {self.first[:12]}"],
                         self.source_problems())

    def test_manifest_and_stack_set_disagree(self):
        doc = self.doc()
        del doc["skills"]["files"]["php-kanon/SKILL.md"]
        doc["skills"]["files"]["old-kanon/SKILL.md"] = "0" * 64
        self.save_manifest(doc)
        problems = self.source_problems()
        self.assertIn("php-kanon/SKILL.md: in the laravel set at the pin but not in the manifest", problems)
        self.assertIn("old-kanon/SKILL.md: in the manifest but not in the laravel set at the pin", problems)

    def test_update_drops_a_skill_that_left_the_set(self):
        sets = json.loads(json.dumps(SETS))
        sets["stacks"]["laravel"]["siblings"] = []
        second = self.set_sets(sets)
        notes, problems = self.update(second)
        self.assertEqual([], problems)
        self.assertIn("removed php-kanon/SKILL.md", notes)
        self.assertFalse(os.path.exists(os.path.join(self.skills, "php-kanon")), "the emptied folder stays")
        self.assertNotIn("php-kanon/SKILL.md", self.doc()["skills"]["files"])
        self.assertEqual([], self.check())

    def test_update_drops_a_file_that_left_a_skill_that_stays(self):
        added = self.move_source(**{"kanon/laravel-kanon/references/extra.md": "# Extra\n"})
        self.update(added)
        extra = os.path.join(self.skills, "laravel-kanon", "references", "extra.md")
        self.assertTrue(os.path.isfile(extra))
        self.git("rm", "--quiet", "kanon/laravel-kanon/references/extra.md")
        self.update(self.commit("third"))
        self.assertFalse(os.path.exists(extra))
        self.assertTrue(os.path.isfile(os.path.join(self.skills, "laravel-kanon", "references", "a.md")))

    def test_update_keeps_and_reports_a_dropped_file_that_was_edited(self):
        sets = json.loads(json.dumps(SETS))
        sets["stacks"]["laravel"]["siblings"] = []
        self.write(self.skills, "php-kanon/SKILL.md", "my edit\n")
        _, problems = self.update(self.set_sets(sets))
        self.assertEqual(1, len(problems))
        self.assertIn("php-kanon/SKILL.md", problems[0])
        self.assertEqual(b"my edit\n", self.read(self.skills, "php-kanon/SKILL.md"))
        self.assertNotIn("php-kanon/SKILL.md", self.doc()["skills"]["files"])

    def test_update_with_an_unknown_stack_changes_nothing(self):
        doc = self.doc()
        doc["skills"]["stack"] = "rails"
        self.save_manifest(doc)
        second = self.move_source(**{"kanon/laravel-kanon/references/a.md": "# A2\n"})
        before = self.snapshot()
        notes, problems = self.update(second)
        self.assertEqual([], notes)
        self.assertEqual(1, len(problems))
        self.assertIn("rails", problems[0])
        self.assertEqual(before, self.snapshot())

    def test_update_without_the_stack_set_file_changes_nothing(self):
        self.git("rm", "--quiet", "playbooks/scripts/stack-sets.json")
        second = self.commit("second")
        before = self.snapshot()
        notes, problems = self.update(second)
        self.assertEqual([], notes)
        self.assertEqual(1, len(problems))
        self.assertIn("stack-sets.json", problems[0])
        self.assertEqual(before, self.snapshot())

    def test_a_manifest_without_skills_still_works(self):
        doc = self.doc()
        del doc["skills"]
        self.save_manifest(doc)
        os.remove(os.path.join(self.skills, "core-kanon", "SKILL.md"))
        self.assertEqual([], self.check(doc))
        self.assertEqual([], sync_rules.source_problems(self.src, self.rules, self.skills, doc))
        self.assertEqual([], self.update(self.first)[1])
        self.assertNotIn("skills", self.doc())
        self.assertFalse(os.path.exists(os.path.join(self.skills, "core-kanon", "SKILL.md")), "update restored a skill")


if __name__ == "__main__":
    unittest.main()
