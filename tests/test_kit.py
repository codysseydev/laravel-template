"""Products created with `--features`. Uses the test-only features of tests/fixtures/kit. No Docker needed."""
import json, os, re, stat, sys, tempfile, unittest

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


class KitTest(unittest.TestCase):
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

    def kit_of(self, features):
        """Writes a kit for one test: name -> (needed features, path in files/ -> text). None of it is in the default set."""
        kit = os.path.join(self.tmp, "kit")
        for name, (needs, files) in features.items():
            for path, text in {"feature.json": json.dumps({"needs": needs, "default": False}),
                               **{os.path.join("files", path): text for path, text in files.items()}}.items():
                os.makedirs(os.path.dirname(os.path.join(kit, name, path)), exist_ok=True)
                with open(os.path.join(kit, name, path), "w", encoding="utf-8") as f:
                    f.write(text)
        return kit

    def assert_refused(self, *extra, message, **kwargs):
        target = os.path.join(tempfile.mkdtemp(dir=self.tmp), "product")
        run = kit_fixture.create(target, "--no-git", *extra, **kwargs)
        self.assertEqual(2, run.code, run.out + run.err)
        self.assertRegex(run.err, message)
        self.assertFalse(os.path.exists(target), extra)

    def assert_modules(self, expected, product):
        """The module list and the module folders hold exactly `expected`."""
        listed = re.findall(r"^        '(\w+)',$", read(os.path.join(product, "modules.php")), re.M)
        self.assertEqual(sorted(expected), sorted(listed))
        self.assertEqual(sorted(expected), sorted(os.listdir(os.path.join(product, "SampleProduct"))))
        for module in expected:
            provider = os.path.join(product, "SampleProduct", module, f"{module}ServiceProvider.php")
            self.assertIn(f"namespace SampleProduct\\{module};", read(provider))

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


class KitSourcesTest(unittest.TestCase):
    """What every feature has to keep to, in the shipped kit and in the test-only one."""

    KITS = (SHIPPED_KIT, TEST_KIT)

    def test_the_test_kit_is_read(self):
        self.assertEqual(["test-notes", "test-polls", "test-tags"], list(new_repo.load_kit(TEST_KIT)))

    def test_names_and_feature_json(self):
        for folder in self.KITS:
            kit = new_repo.load_kit(folder)
            for feature in kit.values():
                with self.subTest(feature.name):
                    self.assertRegex(feature.name, r"^[a-z][a-z0-9-]*$")
                    self.assertNotEqual("default", feature.name)
                    self.assertIsInstance(feature.default, bool)
                    self.assertIsInstance(feature.needs, list)
                    for needed in feature.needs:
                        self.assertIsInstance(needed, str)
                        self.assertIn(needed, kit)

    def test_module_names(self):
        """A module of the template would be listed twice in modules.php, and so would two spellings of one name."""
        for folder in self.KITS:
            spellings = {new_repo.SAMPLE_MODULE.lower(): ("template", None)}
            for feature in new_repo.load_kit(folder).values():
                for module in feature.modules:
                    with self.subTest(feature=feature.name, module=module):
                        owner, spelling = spellings.setdefault(module.lower(), (feature.name, module))
                        self.assertEqual(spelling, module, f"{owner} has this module name already")

    def test_no_feature_carries_a_file_that_exists_already(self):
        """Ignores case, because two such paths are one file on a Mac."""
        def files(root):
            return sorted(os.path.relpath(p, root).lower() for p in all_paths(root) if not os.path.isdir(p))

        for folder in self.KITS:
            owners, clashes = dict.fromkeys(files(TEMPLATE), "template"), []
            for feature in new_repo.load_kit(folder).values():
                for path in files(feature.files):
                    if path in owners:
                        clashes.append(f"{path}: {owners[path]} and {feature.name}")
                    owners[path] = feature.name
            self.assertEqual([], clashes)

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
