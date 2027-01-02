"""Products created with `--features`. Uses the test-only features of tests/fixtures/kit. No Docker needed."""
import json, os, re, shutil, stat, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit_fixture, test_new_repo
from kit_fixture import REPO, TEST_KIT, new_repo
from test_new_repo import EM_DASH, PRIVATE_WORDS, TEMPLATE, all_paths, file_texts, read

SHIPPED_KIT = os.path.join(REPO, "kit")
NOTHING_YET = "no feature can be chosen yet"


def tree(root):
    """Relative path -> what a user gets there: kind, mode, and the bytes of a file or the target of a link."""
    found = {}
    for path in all_paths(root):
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            content = os.readlink(path)
        elif stat.S_ISREG(mode):
            with open(path, "rb") as f:
                content = f.read()
        else:
            content = None
        found[os.path.relpath(path, root)] = (stat.S_IFMT(mode), stat.S_IMODE(mode), content)
    return found


class KitTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def build(self, *extra, **kwargs):
        """Creates a product in a new folder and returns the folder and what the script printed."""
        target = os.path.join(tempfile.mkdtemp(dir=self.tmp), "product")
        run = kit_fixture.create(target, "--no-git", *extra, **kwargs)
        self.assertEqual(0, run.code, run.out + run.err)
        return target, run.out

    def write_kit(self, features):
        """Writes a kit for one test in a new folder: name -> path in the folder of the feature -> text or bytes."""
        kit = os.path.join(tempfile.mkdtemp(dir=self.tmp), "kit")
        os.makedirs(kit)
        for name, files in features.items():
            for path, content in files.items():
                os.makedirs(os.path.dirname(os.path.join(kit, name, path)), exist_ok=True)
                with open(os.path.join(kit, name, path), "wb") as f:
                    f.write(content if isinstance(content, bytes) else content.encode())
        return kit

    def kit_of(self, features, hidden=(), default=()):
        """Writes a kit for one test: name -> (needed features, path in files/ -> text)."""
        return self.write_kit({name: {
            "feature.json": json.dumps({"needs": needs, "default": name in default, "hidden": name in hidden}),
            **{os.path.join("files", path): text for path, text in files.items()},
        } for name, (needs, files) in features.items()})

    def kit_with_changes(self, **changes):
        """Writes a kit for one test: name -> shared file -> edits."""
        return self.write_kit({name: {"feature.json": json.dumps({"needs": [], "default": False, "hidden": False}),
                                      "changes.json": json.dumps(edits)} for name, edits in changes.items()})

    def changed(self, path, **edits):
        """The text of a shared file in a product with the features of `edits`, which all change that file."""
        kit = self.kit_with_changes(**{name: {path: its_edits} for name, its_edits in edits.items()})
        return read(os.path.join(self.build("--features", ",".join(edits), kit=kit)[0], path))

    def assert_refused(self, *extra, message, **kwargs):
        target = os.path.join(tempfile.mkdtemp(dir=self.tmp), "product")
        run = kit_fixture.create(target, "--no-git", *extra, **kwargs)
        self.assertEqual(2, run.code, run.out + run.err)
        self.assertRegex(run.err, message)
        self.assertEqual(1, run.err.count("\n"), run.err)
        self.assertFalse(os.path.exists(target), extra)

    def assert_modules(self, expected, product):
        """The module list and the module folders hold exactly `expected`."""
        listed = re.findall(r"^        '(\w+)',$", read(os.path.join(product, "modules.php")), re.M)
        self.assertEqual(sorted(expected), sorted(listed))
        self.assertEqual(sorted(expected), sorted(os.listdir(os.path.join(product, "SampleProduct"))))
        for module in expected:
            provider = os.path.join(product, "SampleProduct", module, f"{module}ServiceProvider.php")
            self.assertIn(f"namespace SampleProduct\\{module};", read(provider))


class KitTest(KitTestCase):
    def test_1_a_needed_feature_is_added_and_named(self):
        product, out = self.build("--features", "test-notes")
        self.assert_modules(["Health", "Notes", "Tags"], product)
        self.assertRegex(out, r"(?m)^Features: test-tags, test-notes$")
        self.assertRegex(out, r"(?m)^Added: test-tags \(needed by test-notes\)$")
        self.assertRegex(out, r"(?m)^Modules: Health, Tags, Notes$")

    def test_1b_needed_features_of_needed_features_are_added_too(self):
        """Also a feature with no module, and two features with files in one module."""
        module = os.path.join("{{PRODUCT_NAMESPACE}}", "Shared")
        provider = "<?php\n\nnamespace {{PRODUCT_NAMESPACE}}\\Shared;\n"
        kit = self.kit_of({"a": (["b"], {os.path.join(module, "A.php"): "<?php\n"}),
                           "b": (["c"], {os.path.join(module, "SharedServiceProvider.php"): provider}),
                           "c": ([], {"c.txt": "{{PRODUCT_NAME}}\n"})})
        product, out = self.build("--features", "a", kit=kit)
        self.assertRegex(out, r"(?m)^Features: c, b, a$")
        self.assertRegex(out, r"(?m)^Added: c \(needed by b\), b \(needed by a\)$")
        self.assert_modules(["Health", "Shared"], product)
        self.assertTrue(os.path.isfile(os.path.join(product, "SampleProduct", "Shared", "A.php")))
        self.assertEqual("Sample Product\n", read(os.path.join(product, "c.txt")))

    def test_2_a_feature_that_was_not_chosen_leaves_nothing_behind(self):
        product, out = self.build("--features", "test-tags")
        self.assert_modules(["Health", "Tags"], product)
        self.assertRegex(out, r"(?m)^Features: test-tags$")
        self.assertNotIn("Added:", out)
        plain, with_tags = tree(self.build()[0]), tree(product)
        changed = {path for path in plain.keys() | with_tags.keys() if plain.get(path) != with_tags.get(path)}
        tags = os.path.join("SampleProduct", "Tags")
        self.assertEqual({"modules.php"}, {p for p in changed if p != tags and not p.startswith(tags + os.sep)})
        for path in changed:
            self.assertNotRegex(path, r"(?i)notes")
            self.assertNotRegex(with_tags[path][2] or b"", rb"(?i)notes")

    def test_3_default_is_the_default_set_and_takes_more_names(self):
        for features, modules in (("default", ["Notes", "Tags"]), ("default,test-polls", ["Notes", "Tags", "Polls"]),
                                  ("default,test-tags", ["Notes", "Tags"])):
            with self.subTest(features):
                product, out = self.build("--features", features)
                self.assert_modules(["Health", *modules], product)
                self.assertNotIn("Added:", out)

    def test_4_the_same_set_gives_the_same_product(self):
        first = tree(self.build("--features", "test-notes,test-tags,test-polls")[0])
        for features in ("test-polls,test-tags,test-notes", "test-polls,test-notes", "test-notes, test-polls", "default,test-polls"):
            with self.subTest(features):
                self.assertEqual(first, tree(self.build("--features", features)[0]))

    def test_5_a_bad_list_is_refused(self):
        for features, message in (("test-nope", r"'test-nope'.*test-notes, test-polls, test-tags"),
                                  ("test-notes,test-nope", r"'test-nope'"), ("Test-Notes", r"'Test-Notes'"),
                                  ("", r"--features.*empty"), ("  ", r"--features.*empty"),
                                  ("test-notes,,test-tags", r"--features.*empty"), ("test-notes,", r"--features.*empty"),
                                  ("test-tags,test-tags", r"'test-tags'.*twice"), ("test-tags, test-tags", r"'test-tags'.*twice"),
                                  ("default,default", r"'default'.*twice")):
            with self.subTest(features):
                self.assert_refused("--features", features, message=message)

    def test_5b_default_is_refused_when_no_feature_is_in_it(self):
        kit = self.kit_of({"extra": ([], {})})
        self.assert_refused("--features", "default", kit=kit, message="no feature is in the default set yet")

    def test_6_a_normal_user_cannot_choose_a_feature_yet(self):
        """Runs the command as a user does, with the kit that this repository ships. It holds no feature today."""
        self.assertEqual({}, new_repo.load_kit(SHIPPED_KIT), "the shipped kit has a feature now, so this test has to "
                         "say what a normal user can choose; keep the refusal of the test-only feature")
        target = os.path.join(self.tmp, "product")
        for features, named in (("default", "default"), ("test-notes", "'test-notes'")):
            with self.subTest(features):
                run = test_new_repo.make(target, ["--features", features])
                self.assertEqual(2, run.returncode, run.stdout + run.stderr)
                self.assertIn(NOTHING_YET, run.stderr)
                self.assertIn(named, run.stderr)
                self.assertFalse(os.path.exists(target))

    def test_7_a_module_named_like_one_of_a_selected_feature_is_refused(self):
        for module, feature in (("Notes", "test-notes"), ("NOTES", "test-notes"), ("NoTes", "test-notes"),
                                ("Tags", "test-tags"), ("TAGS", "test-tags")):
            with self.subTest(module):
                self.assert_refused("--features", "test-notes", "--modules", f"Orders,{module}",
                                    message=f"'{module}'.*{feature}")

    def test_7b_the_same_module_name_is_accepted_without_that_feature(self):
        self.assert_modules(["Health", "NOTES"], self.build("--modules", "NOTES")[0])
        product, out = self.build("--features", "test-polls", "--modules", "NOTES")
        self.assert_modules(["Health", "Polls", "NOTES"], product)
        self.assertRegex(out, r"(?m)^Modules: Health, Polls, NOTES$")

    def test_7c_the_module_of_the_template_is_refused_in_any_case(self):
        for module in ("Health", "HEALTH", "HeaLth"):
            with self.subTest(module):
                self.assert_refused("--modules", module, message=f"'{module}'.*already in the template")
        self.assert_modules(["Health", "Healthy"], self.build("--modules", "Healthy")[0])

    def test_8_without_the_flag_the_kit_changes_nothing(self):
        empty = os.path.join(self.tmp, "empty-kit")
        os.makedirs(empty)
        for extra in ([], ["--modules", "Orders"]):
            with self.subTest(extra):
                (with_kit, out), (without_kit, _) = self.build(*extra), self.build(*extra, kit=empty)
                found = tree(with_kit)
                self.assertEqual(tree(without_kit), found)
                self.assertEqual(stat.S_IFLNK, found[os.path.join(".claude", "rules")][0])
                self.assertNotRegex(out, r"Features:|Added:")


CORS = "config/cors.php"
ENV = ".env.example"
MAX_AGE = "'max_age' => 600,"


class SharedFileTest(KitTestCase):
    """Features that change files of template/."""

    def test_a_feature_changes_five_kinds_of_shared_things(self):
        product, _ = self.build("--features", "test-stamps", allow_hidden=True)
        self.assertRegex(read(os.path.join(product, "bootstrap", "providers.php")),
                         r"(?s)\nuse Framework\\Ink\\InkServiceProvider;\n.*\n    InkServiceProvider::class,\n")
        self.assertIn("'health.limit' => LimitStatusRequests::class, 'stamps.label' => LabelStamps::class]",
                      read(os.path.join(product, "bootstrap", "app.php")))
        self.assertIn("'ink' => env('STAMP_INK'),", read(os.path.join(product, "config", "services.php")))
        self.assertRegex(read(os.path.join(product, ENV)), r"(?m)^STAMP_INK=violet$")
        stamps = os.path.join(product, "SampleProduct", "Stamps")
        self.assertIn("Route::get('/stamps'", read(os.path.join(stamps, "stamps-routes.php")))
        self.assertIn("Schema::create('stamps'", read(os.path.join(stamps, "Migrations", "2027_01_02_000001_create_stamps_table.php")))

    def test_a_product_without_the_feature_has_none_of_its_changes(self):
        product, _ = self.build("--features", "test-tags", allow_hidden=True)
        for path in all_paths(product):
            self.assertNotRegex(os.path.relpath(path, product), r"(?i)stamp|/Ink")
        for path, text in file_texts(product):
            self.assertNotRegex(text, r"STAMP_INK|InkServiceProvider|LabelStamps|'stamps'", path)

    def test_two_features_change_one_file_in_any_order(self):
        product, _ = self.build("--features", "test-polls,test-stamps", allow_hidden=True)
        self.assertEqual(tree(product), tree(self.build("--features", "test-stamps,test-polls", allow_hidden=True)[0]))
        app = read(os.path.join(product, "bootstrap", "app.php"))
        self.assertEqual(1, app.count("->alias("))
        for alias in ("'health.limit' => LimitStatusRequests::class", "'polls.label' => LabelPolls::class",
                      "'stamps.label' => LabelStamps::class"):
            self.assertRegex(app, r"->alias\(\[.*" + re.escape(alias) + r".*\]\);")
        env = read(os.path.join(product, ENV))
        self.assertRegex(env, r"(?m)^POLL_DAYS=7$")
        self.assertRegex(env, r"(?m)^STAMP_INK=violet$")

    def test_each_form_of_an_edit(self):
        before = read(os.path.join(TEMPLATE, CORS))
        for edit, old, new in (
                ({"after": "'max_age' => 600", "add": " + 1"}, "'max_age' => 600,", "'max_age' => 600 + 1,"),
                ({"before": "600,", "add": "1 + "}, "'max_age' => 600,", "'max_age' => 1 + 600,"),
                ({"after": "'max_age'", "add": ["    // one", "    // two"]},
                 "    'max_age' => 600,\n", "    'max_age' => 600,\n    // one\n    // two\n"),
                ({"after": "'max_age' => 600,\n", "add": ["    // one"]},
                 "    'max_age' => 600,\n", "    'max_age' => 600,\n    // one\n"),
                ({"before": "600,", "add": ["    // one", "    // two"]},
                 "    'max_age' => 600,\n", "    // one\n    // two\n    'max_age' => 600,\n"),
                ({"before": "<?php", "add": ["#!/usr/bin/env php"]}, "<?php\n", "#!/usr/bin/env php\n<?php\n"),
                ({"replace": "600,", "with": "60,"}, "'max_age' => 600,", "'max_age' => 60,"),
                ({"replace": "    'max_age' => 600,", "with": ["    // one", "    // two"]},
                 "    'max_age' => 600,\n", "    // one\n    // two\n"),
                ({"replace": "    'max_age' => 600,\n\n", "with": ""}, "    'max_age' => 600,\n\n", "")):
            with self.subTest(edit):
                self.assertEqual(before.replace(old, new), self.changed(CORS, a=[edit]))

    def test_tokens_in_an_edit_are_filled_like_those_of_the_file(self):
        """Also in the anchor, which is looked up before the tokens are filled. The use block is sorted again."""
        kit = self.kit_with_changes(a={
            "bootstrap/app.php": [{"before": "use {{PRODUCT_NAMESPACE}}\\Health\\", "add": ["use {{PRODUCT_NAMESPACE}}\\Zoo\\Ape;"]}],
            "public/index.php": [{"after": "<?php", "add": ["// {{PRODUCT_NAME}}"]}]})
        product, _ = self.build("--features", "a", kit=kit)
        self.assertRegex(read(os.path.join(product, "bootstrap", "app.php")),
                         r"\nuse SampleProduct\\Health\\\S+;\nuse SampleProduct\\Zoo\\Ape;\n")
        self.assertIn("<?php\n// Sample Product\n", read(os.path.join(product, "public", "index.php")))

    def test_a_changed_file_keeps_its_mode(self):
        kit = self.kit_with_changes(a={"artisan": [{"after": "<?php", "add": ["// one"]}]})
        artisan = os.path.join(self.build("--features", "a", kit=kit)[0], "artisan")
        self.assertIn("// one\n", read(artisan))
        self.assertEqual(stat.S_IMODE(os.stat(os.path.join(TEMPLATE, "artisan")).st_mode), stat.S_IMODE(os.stat(artisan).st_mode))

    def test_insertions_at_one_point_come_in_the_order_of_the_features(self):
        text = self.changed(CORS, b=[{"before": MAX_AGE, "add": ["    // b"]}],
                            a=[{"before": "'max_age'", "add": ["    // a1"]}, {"before": MAX_AGE, "add": ["    // a2"]}])
        self.assertIn("    // a1\n    // a2\n    // b\n    'max_age' => 600,\n", text)

    def test_whole_lines_do_not_split_the_line_of_another_edit(self):
        """Both edits are at the start of one line, and the feature with the text in the line comes first."""
        text = self.changed(ENV, a=[{"before": "APP_LOCALE=en", "add": "# "}], b=[{"before": "APP_LOCALE=en", "add": ["B=1"]}])
        self.assertIn("\nB=1\n# APP_LOCALE=en\n", text)

    def test_edits_next_to_each_other_are_all_made(self):
        for first, second, expected in (
                ({"replace": "'max_age'", "with": "'min_age'"}, {"replace": " => 600,", "with": " => 1,"}, "    'min_age' => 1,\n"),
                ({"replace": "'max_age'", "with": "'min_age'"}, {"after": " => 600,", "add": " // b"}, "    'min_age' => 600, // b\n"),
                ({"replace": " => 600,", "with": " => 1,"}, {"after": "'max_age'", "add": " /*b*/"}, "    'max_age' /*b*/ => 1,\n"),
                ({"replace": "'max_age'", "with": "'min_age'"}, {"before": " => 600,", "add": " /* b */"}, "    'min_age' /* b */ => 600,\n"),
                ({"replace": "'max_age'", "with": "'min_age'"}, {"after": "600,", "add": ["    // b"]}, "    'min_age' => 600,\n    // b\n")):
            with self.subTest(second):
                self.assertIn(expected, self.changed(CORS, a=[first], b=[second]))

    def test_edits_that_cannot_both_be_made_stop(self):
        replaced = {"replace": "'max_age' => 600,", "with": "'max_age' => 60,"}
        for other in (replaced, {"replace": "600,", "with": "70,"}, {"replace": "'max_age' => 600,", "with": "'max_age' => 70,"},
                      {"after": "'max_age'", "add": " "}, {"after": "600,", "add": ["    // b"]}, {"before": MAX_AGE, "add": ["    // b"]},
                      {"before": MAX_AGE, "add": "'max_age' => 60,"}, {"replace": "    'max_age' => 600,\n", "with": ""}):
            for first, second in ((replaced, other), (other, replaced)):
                with self.subTest(first=first, second=second):
                    kit = self.kit_with_changes(a={CORS: [first]}, b={CORS: [second]})
                    self.assert_refused("--features", "a,b", kit=kit, message=r"conflict in config/cors\.php between '[ab]' and '[ab]'.*max_age")
                    kit = self.kit_with_changes(a={CORS: [first, second]})
                    self.assert_refused("--features", "a", kit=kit, message=r"conflict in config/cors\.php between two edits of 'a'.*max_age")

    def test_an_insertion_inside_a_replaced_text_stops(self):
        """The anchors do not overlap, but the new lines go below a line break that the other feature replaces."""
        for replaced in (",\n\n    'supports_credentials'", " => 600,\n"):
            with self.subTest(replaced):
                kit = self.kit_with_changes(a={CORS: [{"after": "'max_age'", "add": ["    // a"]}]}, b={CORS: [{"replace": replaced, "with": ","}]})
                self.assert_refused("--features", "a,b", kit=kit, message="conflict in config/cors.php between 'b' and 'a'.*max_age")

    def test_the_same_lines_of_two_features_are_all_made(self):
        """Each feature wraps the line in a block of its own, so the file needs both closing lines."""
        def wrap(condition):
            return [{"before": "$exceptions->shouldRenderJsonWhen(", "add": [f"        if ({condition}) {{"]},
                    {"after": "$request->expectsJson(),\n        );", "add": ["        }"]}]

        text = self.changed("bootstrap/app.php", a=wrap("$a"), b=wrap("$b"))
        self.assertIn("        if ($a) {\n        if ($b) {\n        $exceptions->shouldRenderJsonWhen(\n", text)
        self.assertIn("        );\n        }\n        }\n    })\n", text)

    def test_texts_at_one_point_of_a_line_stop(self):
        for path, edit, first, second in (
                (CORS, {"after": "'exposed_headers' => ["}, "'X-A'", "'X-B'"), (CORS, {"after": MAX_AGE}, " // a", " 'y' => 1,"),
                (CORS, {"after": MAX_AGE}, " // a", " // a"), (CORS, {"after": "'max_age' => 600"}, ", 'x' => 1", " + 1"),
                (CORS, {"before": MAX_AGE}, "'x' => 1,", "'y' => 1, // b "), (ENV, {"before": "LOG_LEVEL=debug"}, "# ", "B=1\n")):
            one, other = {**edit, "add": first}, {**edit, "add": second}
            with self.subTest(first=first, second=second):
                text = re.escape(repr(first)) + ".*" + re.escape(repr(second))
                kit = self.kit_with_changes(a={path: [one]}, b={path: [other]})
                self.assert_refused("--features", "a,b", kit=kit, message=f"conflict in {re.escape(path)} between 'a' and 'b'.*{text}")
                kit = self.kit_with_changes(a={path: [one, other]})
                self.assert_refused("--features", "a", kit=kit, message=f"conflict in {re.escape(path)} between two edits of 'a'.*{text}")

    def test_texts_at_one_point_of_a_line_that_stay_a_list_are_accepted(self):
        for edit, first, second, expected in (
                ({"after": "'PATCH'"}, ", 'A'", " , 'B'", "'PATCH', 'A' , 'B', 'DELETE'"),
                ({"before": "'DELETE'"}, "'A', ", "'B', ", "'PATCH', 'A', 'B', 'DELETE'")):
            with self.subTest(first=first, second=second):
                self.assertIn(expected, self.changed(CORS, a=[{**edit, "add": first}], b=[{**edit, "add": second}]))

    def test_a_variable_that_would_be_there_twice_stops(self):
        for path in (ENV, ".env.ci"):
            for first, second in (({"after": "APP_DEBUG=true", "add": ["NEW=1"]}, {"after": "APP_DEBUG=true", "add": ["NEW=2"]}),
                                  ({"after": "APP_DEBUG=true", "add": ["NEW=1"]}, {"after": "APP_DEBUG=true", "add": ["NEW=1"]}),
                                  ({"after": "APP_DEBUG=true", "add": ["NEW=1"]}, {"after": "LOG_LEVEL=debug", "add": ["NEW=1"]}),
                                  ({"after": "APP_DEBUG=true", "add": "\nNEW=1"}, {"before": "LOG_LEVEL=debug", "add": ["A=1", "export NEW = 1"]})):
                with self.subTest(path, first=first, second=second):
                    kit = self.kit_with_changes(a={path: [first]}, b={path: [second]})
                    self.assert_refused("--features", "a,b", kit=kit, message=re.escape(f"conflict in {path} between 'a' and 'b'") + ".*'NEW'")
            with self.subTest("a variable of the template", path=path):
                kit = self.kit_with_changes(a={path: [{"after": "LOG_LEVEL=debug", "add": ["APP_DEBUG=false"]}]})
                self.assert_refused("--features", "a", kit=kit, message=r"'template/' and 'a'.*'APP_DEBUG'")

    def test_names_that_only_look_like_one_variable_are_accepted(self):
        text = self.changed(ENV, a=[{"after": "APP_DEBUG=true", "add": ["NEW=1", "# NEW=3"]}],
                            b=[{"after": "APP_DEBUG=true", "add": ["NEW_B=2", "MY_NEW=NEW=1"]}])
        self.assertIn("APP_DEBUG=true\nNEW=1\n# NEW=3\nNEW_B=2\nMY_NEW=NEW=1\n", text)

    def test_an_array_key_that_two_features_add_stops(self):
        for first, second in (("'x' => 1,", "'x' => 1,"), ("'x' => 1,", "'x' => 2,"), ("'x' => 1,", "'a' => ['y' => 1], \"x\" => 2,"),
                              ("'a' => 1, /* ( */ 'x' => 1,", "// 'b' => [\n'x' => fn (): int => 1,"),
                              ("{{PRODUCT_NAMESPACE}}\\A::class => 1,", "{{PRODUCT_NAMESPACE}}\\A::class => 2,")):
            with self.subTest(first=first, second=second):
                kit = self.kit_with_changes(a={CORS: [{"after": MAX_AGE, "add": [first]}]}, b={CORS: [{"after": MAX_AGE, "add": [second]}]})
                self.assert_refused("--features", "a,b", kit=kit, message=r"conflict in config/cors\.php between 'a' and 'b'.*(x|A::class)'")

    def test_other_array_keys_are_accepted(self):
        for first, second in (("'x' => ['driver' => 1],", "'y' => ['driver' => 2],"),
                              ("'x' => ['a', 'driver' => 1],", "'y' => ['b', 'driver' => 2],"), ("fn (): int => 1,", "fn (): int => 2,"), ("'x' => 'y => 1',", "'y' => 1,"),
                              ("'x' => fn (): int => 1,", "'y' => fn (): int => 2,"), ("// 'y' => 1,", "'y' => 1,")):
            with self.subTest(first=first, second=second):
                text = self.changed(CORS, a=[{"after": MAX_AGE, "add": [first]}], b=[{"after": MAX_AGE, "add": [second]}])
                self.assertIn(f"{first}\n{second}\n", text)

    def test_an_import_that_two_features_add_is_there_once(self):
        both, path = "use {{PRODUCT_NAMESPACE}}\\Both;", "bootstrap/app.php"
        text = self.changed(path, a=[{"before": "use Illuminate\\Http\\Request;", "add": [both, "use Framework\\A;"]}],
                            b=[{"after": "use Illuminate\\Http\\Request;", "add": ["use Framework\\B;", both]}])
        for line in ("use SampleProduct\\Both;", "use Framework\\A;", "use Framework\\B;"):
            self.assertEqual(1, text.split("\n").count(line), text)

    def test_an_anchor_that_is_not_there_exactly_once_stops(self):
        for anchor, message in (("'nope'", "does not have the text \"'nope'\""), ("=> [", "has more than once the text '=> \\['"),
                                ("SampleProduct", "does not have")):
            with self.subTest(anchor):
                kit = self.kit_with_changes(a={CORS: [{"after": anchor, "add": "x"}]})
                self.assert_refused("--features", "a", kit=kit, message=r"kit/a/changes\.json: config/cors\.php " + message)
        with self.subTest("two places that overlap, in the one === of the file"):
            kit = self.kit_with_changes(a={CORS: [{"after": "==", "add": "x"}]})
            self.assert_refused("--features", "a", kit=kit, message="has more than once the text '=='")

    def test_an_anchor_in_the_text_of_another_feature_stops(self):
        kit = self.kit_with_changes(a={CORS: [{"after": MAX_AGE, "add": ["    // one"]}]}, b={CORS: [{"after": "// one", "add": "x"}]})
        self.assert_refused("--features", "a,b", kit=kit, message=r"b/changes\.json: config/cors\.php does not have the text '// one'")

    def test_a_file_that_cannot_be_changed_stops(self):
        for path, message in (("config/nope.php", "is not a file of template/.*files/"), ("Config/cors.php", "is not a file of template/"),
                              ("./config/cors.php", "is not a file of template/"), ("../README.md", "is not a file of template/"),
                              ("config", "is not a file of template/"), (".claude/rules/index.md", "is not a file of template/"),
                              (".cache/x", "is not a file of template/"), ("modules.php", "the script writes"),
                              ("composer.json", "packages for single features are not supported yet"),
                              ("composer.lock", "packages for single features are not supported yet")):
            with self.subTest(path):
                kit = self.kit_with_changes(a={path: [{"after": "a", "add": "x"}]})
                self.assert_refused("--features", "a", kit=kit, message=re.escape(f"kit/a/changes.json: {path} ") + ".*" + message)

    def test_a_file_that_is_there_already_stops(self):
        for files, message in (({"a": "docs/new.md", "b": "docs/new.md"}, "'a' has docs/new.md and 'b' has docs/new.md"),
                               ({"a": "docs/new.md", "b": "Docs/NEW.md"}, "'a' has docs/new.md and 'b' has Docs/NEW.md"),
                               ({"a": "docs/new", "b": "docs/new/b.md"}, "'a' has docs/new and 'b' has docs/new/b.md"),
                               ({"a": "docs/new/a.md", "b": "docs/new"}, "'b' has docs/new and 'a' has docs/new/a.md"),
                               ({"a": "config/CORS.php"}, "'template/' has config/cors.php and 'a' has config/CORS.php.*changes.json"),
                               ({"a": "config"}, "'a' has config and 'template/' has config/"),
                               ({"a": ".claude/rules/index.md"}, "'template/' has .claude/rules and 'a' has .claude/rules/index.md")):
            with self.subTest(files):
                kit = self.kit_of({name: ([], {path: "x\n"}) for name, path in files.items()})
                self.assert_refused("--features", ",".join(files), kit=kit, message=message)

    def test_the_folder_files_of_a_mac_do_not_stop_the_script(self):
        template = os.path.join(self.tmp, "template")
        os.makedirs(template)
        with open(os.path.join(template, ".DS_Store"), "w", encoding="utf-8") as f:
            f.write("mac\n")
        kit = self.kit_of({name: ([], {".DS_Store": "mac\n", f"docs/{name}.md": name, "docs/.DS_Store": "mac\n"}) for name in "ab"})
        with mock.patch.object(new_repo, "TEMPLATE", template):
            product, _ = self.build("--features", "a,b", kit=kit)
        self.assertEqual("b", read(os.path.join(product, "docs", "b.md")))


class KitFaultTest(KitTestCase):
    """A fault in the kit is a message that names the file, never a traceback."""

    FEATURE = {"needs": [], "default": False, "hidden": False}

    def test_features_that_need_each_other_stop(self):
        for needs, circle in (({"a": ["a"]}, "a -> a"), ({"a": ["b"], "b": ["a"]}, "a -> b -> a"),
                              ({"a": ["b"], "b": ["c"], "c": ["a"]}, "a -> b -> c -> a"),
                              ({"a": ["b"], "b": ["c"], "c": ["b"]}, "b -> c -> b")):
            kit = self.kit_of({"free": ([], {}), **{name: (needed, {}) for name, needed in needs.items()}})
            for features in ("a", "free"):
                with self.subTest(circle, features=features):
                    self.assert_refused("--features", features, kit=kit, message=f"circle: {circle}$")

    def test_two_ways_to_one_feature_are_not_a_circle(self):
        kit = self.kit_of({"a": (["b", "c"], {}), "b": (["d"], {}), "c": (["d"], {}), "d": ([], {})})
        self.assertRegex(self.build("--features", "a", kit=kit)[1], "(?m)^Features: d, b, c, a$")

    def test_a_fault_in_feature_json(self):
        good = json.dumps(self.FEATURE)
        for content, message in (
                (None, "cannot be read"), (b"\xff\xfe", "is not UTF-8"), ("{\n  nope", "not valid JSON: .*line 2 column 3"),
                ("", "not valid JSON"), ("[]", "must be a JSON object"), ('{"needs": [], "default": false}', "'hidden' is missing"),
                ('{"default": true, "hidden": false}', "'needs' is missing"), ('{"needs": [], "hidden": false}', "'default' is missing"),
                (good[:-1] + ', "need": []}', "unknown key 'need'"), (good[:-1] + ', "needs": []}', "the key 'needs' is there twice"),
                (json.dumps({**self.FEATURE, "needs": "abc"}), "'needs' must be a list"),
                (json.dumps({**self.FEATURE, "needs": [1]}), "'needs' must be a list"),
                (json.dumps({**self.FEATURE, "default": "false"}), "'default' must be true or false"),
                (json.dumps({**self.FEATURE, "hidden": 0}), "'hidden' must be true or false"),
                (json.dumps({**self.FEATURE, "needs": ["nope"]}), "needs 'nope', which is not a feature")):
            with self.subTest(content):
                kit = self.write_kit({"a": {"files/a.txt": "a"} if content is None else {"feature.json": content}, "b": {"feature.json": good}})
                self.assert_refused("--features", "b", kit=kit, message=r"^error: kit/a/feature\.json: .*" + message)

    def test_a_fault_in_changes_json(self):
        def edit(**keys):
            return json.dumps({CORS: [keys]})

        for content, message in (
                (b"\xff", "is not UTF-8"), ("{\n  nope", "not valid JSON: .*line 2 column 3"), ("[]", "must be a JSON object"),
                ('{"x": [], "x": []}', "the key 'x' is there twice"), ('{"x": [{"after": "a", "add": "b", "add": "c"}]}', "the key 'add' is there twice"),
                ('{"config/cors.php": {}}', "'config/cors.php' must have a list of edits"), ('{"config/cors.php": ["x"]}', "an edit has the keys"),
                (edit(after="a"), "an edit has the keys"), (edit(add="a"), "an edit has the keys"), (edit(), "an edit has the keys"),
                (edit(after="a", **{"with": "b"}), "an edit has the keys"), (edit(replace="a", add="b"), "an edit has the keys"),
                (edit(after="a", before="a", add="b"), "an edit has the keys"), (edit(after="a", add="b", why="c"), "an edit has the keys"),
                (edit(after="", add="b"), "'after' must be a text that is not empty"), (edit(before=["a"], add="b"), "'before' must be a text"),
                (edit(after="a", add=1), "'add' must be a text or a list of lines"), (edit(after="a", add=["b", 1]), "'add' must be a text or a list"),
                (edit(replace="a", **{"with": None}), "'with' must be a text or a list"),
                (edit(after="a", add=""), "'add' is empty"), (edit(after="a", add=[]), "'add' is empty")):
            with self.subTest(content):
                good = json.dumps(self.FEATURE)
                kit = self.write_kit({"a": {"feature.json": good, "changes.json": content}, "b": {"feature.json": good}})
                self.assert_refused("--features", "b", kit=kit, message=r"^error: kit/a/changes\.json: .*" + message)


class HiddenFeatureTest(KitTestCase):
    def test_a_hidden_feature_is_refused(self):
        for features in ("test-stamps", "test-tags,test-stamps", "default,test-stamps"):
            with self.subTest(features):
                self.assert_refused("--features", features, message="'test-stamps' cannot be chosen yet$")

    def test_the_same_name_works_in_the_tests_of_the_template(self):
        product, out = self.build("--features", "test-stamps", allow_hidden=True)
        self.assert_modules(["Health", "Stamps"], product)
        self.assertRegex(out, "(?m)^Features: test-stamps$")

    def test_a_feature_that_needs_a_hidden_one_is_refused(self):
        kit = self.kit_of({"a": (["b"], {}), "b": (["c"], {}), "c": ([], {}), "d": ([], {})}, hidden=["c"], default=["a", "d"])
        for features in ("a", "b", "d,a", "default"):
            with self.subTest(features):
                self.assert_refused("--features", features, kit=kit, message=r"'c' cannot be chosen yet \(needed by b\)$")
        self.build("--features", "d", kit=kit)
        self.assertRegex(self.build("--features", "a", kit=kit, allow_hidden=True)[1], "(?m)^Features: c, b, a$")

    def test_a_hidden_feature_is_never_in_the_default_set(self):
        """test-stamps has "default": true."""
        for allow_hidden in (False, True):
            with self.subTest(allow_hidden=allow_hidden):
                _, out = self.build("--features", "default", allow_hidden=allow_hidden)
                self.assertRegex(out, "(?m)^Features: test-tags, test-notes$")

    def test_an_unknown_name_does_not_lead_to_a_hidden_feature(self):
        self.assert_refused("--features", "test-nope", message="choose from test-notes, test-polls, test-tags$")
        self.assert_refused("--features", "test-nope", allow_hidden=True, message="test-polls, test-stamps, test-tags$")
        kit = self.kit_of({"a": (["b"], {}), "b": ([], {}), "c": ([], {})}, hidden=["b"])
        self.assert_refused("--features", "nope", kit=kit, message="choose from c$")

    def test_a_kit_with_only_hidden_features_has_nothing_to_choose(self):
        kit = self.kit_of({"a": ([], {}), "b": (["a"], {})}, hidden=["a"], default=["a"])
        for features in ("default", "nope"):
            with self.subTest(features):
                self.assert_refused("--features", features, kit=kit, message=f"{NOTHING_YET}$")

    def test_a_normal_user_cannot_choose_a_hidden_feature(self):
        """Runs the real command in a copy of this repository whose kit has a hidden feature."""
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(os.path.join(repo, "scripts"))
        shutil.copy(test_new_repo.SCRIPT, os.path.join(repo, "scripts"))
        shutil.copytree(TEST_KIT, os.path.join(repo, "kit"))
        for folder in ("template", "module-template"):
            os.symlink(os.path.join(REPO, folder), os.path.join(repo, folder))

        def run(*args):
            return subprocess.run([sys.executable, os.path.join(repo, "scripts", "new-repo.py"), *args], capture_output=True, text=True)

        target = os.path.join(self.tmp, "product")
        product = ["--name", "Sample Product", "--slug", "sample-product", "--pitch", "One line.", "--target", target, "--no-git"]
        refused = run(*product, "--features", "test-stamps")
        self.assertEqual((2, "", "error: feature 'test-stamps' cannot be chosen yet\n"), (refused.returncode, refused.stdout, refused.stderr))
        self.assertFalse(os.path.exists(target))
        self.assertEqual(2, run(*product, "--features", "test-stamps", "--allow-hidden").returncode)
        self.assertFalse(os.path.exists(target))
        accepted = run(*product, "--features", "default")
        self.assertEqual(0, accepted.returncode, accepted.stderr)
        self.assertIn("Features: test-tags, test-notes\n", accepted.stdout)
        self.assertNotRegex(run("--help").stdout, r"(?i)hidden|stamps")


class KitSourcesTest(unittest.TestCase):
    """What every feature has to keep to, in the shipped kit and in the test-only one."""

    KITS = (SHIPPED_KIT, TEST_KIT)

    def test_the_test_kit_is_read(self):
        self.assertEqual(["test-notes", "test-polls", "test-stamps", "test-tags"], list(new_repo.load_kit(TEST_KIT)))

    def test_names(self):
        for folder in self.KITS:
            for name in new_repo.load_kit(folder):
                with self.subTest(name):
                    self.assertRegex(name, r"^[a-z][a-z0-9-]*$")
                    self.assertNotEqual("default", name)

    def test_no_visible_feature_needs_a_hidden_one(self):
        for folder in self.KITS:
            kit = new_repo.load_kit(folder)
            for feature in kit.values():
                hidden = [name for name in new_repo.with_needs([feature.name], kit) if kit[name].hidden]
                with self.subTest(feature.name):
                    self.assertTrue(feature.hidden or not hidden, hidden)

    def test_module_names(self):
        """A module of the template would be listed twice in modules.php, and so would two spellings of one name."""
        for folder in self.KITS:
            spellings = {new_repo.SAMPLE_MODULE.lower(): ("template", None)}
            for feature in new_repo.load_kit(folder).values():
                for module in feature.modules:
                    with self.subTest(feature=feature.name, module=module):
                        owner, spelling = spellings.setdefault(module.lower(), (feature.name, module))
                        self.assertEqual(spelling, module, f"{owner} has this module name already")

    def test_every_set_of_features_fits_together(self):
        """Files and changes clash in pairs, so when all features fit together, every smaller set does too. A feature
        alone is checked as well: it may add a variable that the template has and another feature takes away."""
        for folder in self.KITS:
            kit = new_repo.load_kit(folder)
            for features in (list(kit.values()), *([feature] for feature in kit.values())):
                with self.subTest([feature.name for feature in features]):
                    new_repo.refuse_taken_paths(features)
                    new_repo.merge_changes(features, os.path.basename(folder))

    def test_every_text_file_of_the_template_ends_with_a_line_break(self):
        """The script relies on it when it adds lines below the last one."""
        for path, text in file_texts(TEMPLATE):
            if text and ".cache" not in os.path.relpath(path, TEMPLATE).split(os.sep):
                self.assertTrue(text.endswith("\n"), path)

    def test_no_private_word_and_no_em_dash(self):
        banned = re.compile(f"{PRIVATE_WORDS.pattern}|{EM_DASH}", re.I)
        for folder in self.KITS:
            self.assertTrue(os.path.isdir(folder), folder)
            for path in all_paths(folder):
                self.assertNotRegex(os.path.relpath(path, folder), banned)
            for path, text in file_texts(folder):
                self.assertNotRegex(text, banned, path)


if __name__ == "__main__":
    unittest.main()
