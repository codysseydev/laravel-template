"""The two generated Kanon check files, template/kanon-phparkitect.php and template/kanon-phpstan.neon, must be
what kanon-compile produces from the pinned commit (scripts/compile-kanon-checks.py holds the rule list and the command).

The test needs Node 22.18 or newer and the pinned commit: from KANON_SKILLS_DIR when that checkout has it,
otherwise from a shallow fetch into template/.cache/codyssey-skills. It fails, it does not skip, when either is
missing, because a skipped test would let a stale file through.
    python3 -m unittest tests.test_kanon_compiled -v"""
import importlib.util, os, re, shutil, subprocess, sys, tempfile, unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(REPO, "scripts", "compile-kanon-checks.py")
TEMPLATE = os.path.join(REPO, "template")
FILES = ("kanon-phparkitect.php", "kanon-phpstan.neon")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check(directory):
    return subprocess.run([sys.executable, SCRIPT, "--check", "--dir", directory], capture_output=True, text=True)


class KanonCompiledFilesTest(unittest.TestCase):
    def test_the_generated_files_are_current(self):
        run = check(TEMPLATE)
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)
        self.assertIn("kanon-phparkitect.php is current", run.stdout)
        self.assertIn("kanon-phpstan.neon is current", run.stdout)

    def test_an_edited_copy_fails_and_is_left_alone(self):
        for name in FILES:
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                for f in FILES:
                    shutil.copy(os.path.join(TEMPLATE, f), tmp)
                path = os.path.join(tmp, name)
                edited = read(path).replace("Do not edit", "Edited by hand", 1) + "\n// hand edit\n"
                with open(path, "w", encoding="utf-8") as f:
                    f.write(edited)
                run = check(tmp)
                self.assertEqual(1, run.returncode, run.stdout + run.stderr)
                self.assertIn(f"{name} is not current", run.stdout + run.stderr)
                self.assertEqual(edited, read(path), "--check must write nothing")

    def test_a_missing_file_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = check(tmp)
            self.assertEqual(1, run.returncode, run.stdout + run.stderr)

    def test_phparkitect_php_requires_the_generated_rules(self):
        text = read(os.path.join(TEMPLATE, "phparkitect.php"))
        self.assertRegex(text, re.compile(r"^\s*\.\.\.require __DIR__\.'/kanon-phparkitect\.php',$", re.M))

    def test_phpstan_neon_includes_the_extension_before_the_generated_items(self):
        text = read(os.path.join(TEMPLATE, "phpstan.neon"))
        extension = re.search(r"^\s*- vendor/spaze/phpstan-disallowed-calls/extension\.neon$", text, re.M)
        generated = re.search(r"^\s*- kanon-phpstan\.neon$", text, re.M)
        self.assertIsNotNone(extension)
        self.assertIsNotNone(generated)
        self.assertLess(extension.start(), generated.start())


if __name__ == "__main__":
    unittest.main()
