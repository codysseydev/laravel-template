"""The three generated Kanon check files, template/kanon-phparkitect.php, template/kanon-phpstan.neon and template/kanon-phpstan-rules.php, must be
what kanon-compile produces from the pinned commit (scripts/compile-kanon-checks.py holds the rule list and the command).

The test needs Node 22.18 or a later 22.x, or Node 24.2 or newer, and the pinned commit: from KANON_SKILLS_DIR
when that checkout has it, otherwise from a shallow fetch into template/.cache/codyssey-skills. It fails, it does
not skip, when either is missing, because a skipped test would let a stale file through.
    python3 -m unittest tests.test_kanon_compiled -v"""
import contextlib, importlib.util, io, os, re, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(REPO, "scripts", "compile-kanon-checks.py")
TEMPLATE = os.path.join(REPO, "template")
FILES = ("kanon-phparkitect.php", "kanon-phpstan.neon", "kanon-phpstan-rules.php")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def check(directory):
    return subprocess.run([sys.executable, SCRIPT, "--check", "--dir", directory], capture_output=True, text=True)


def load_script():
    spec = importlib.util.spec_from_file_location("compile_kanon_checks", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fake_node(folder, version, compiler=""):
    """A node that prints `version`. `compiler` is the shell code it runs in place of compile.mjs; $2 is the tool."""
    path = os.path.join(folder, "node")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'#!/bin/sh\nif [ "$1" = --version ]; then echo v{version}; exit 0; fi\n{compiler}\n')
    os.chmod(path, 0o755)


class KanonCompiledFilesTest(unittest.TestCase):
    def test_the_generated_files_are_current(self):
        run = check(TEMPLATE)
        self.assertEqual(0, run.returncode, run.stdout + run.stderr)
        self.assertIn("kanon-phparkitect.php is current", run.stdout)
        self.assertIn("kanon-phpstan.neon is current", run.stdout)
        self.assertIn("kanon-phpstan-rules.php is current", run.stdout)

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

    def test_node_versions_the_compiler_accepts(self):
        cases = {"22.17.0": False, "22.18.0": True, "23.11.1": False, "24.1.0": False, "24.2.0": True, "26.0.0": True}
        script = load_script()
        for version, accepted in cases.items():
            with self.subTest(version), tempfile.TemporaryDirectory() as tmp:
                fake_node(tmp, version)
                with mock.patch.dict(os.environ, {"PATH": tmp}):
                    if accepted:
                        self.assertEqual(os.path.join(tmp, "node"), script.check_node())
                    else:
                        with self.assertRaises(script.Unavailable) as raised:
                            script.check_node()
                        self.assertIn("Node 22.18 or a later 22.x, or Node 24.2 or newer", str(raised.exception))

    def test_missing_git_exits_2_with_one_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_node(tmp, "24.2.0")
            run = subprocess.run([sys.executable, SCRIPT, "--check"], capture_output=True, text=True,
                                 env={**os.environ, "PATH": tmp})
        self.assertEqual(2, run.returncode, run.stdout + run.stderr)
        self.assertEqual("error: git is not installed.\n", run.stderr)

    def main(self, *args, **constants):
        """Runs the script's main with some of its constants replaced. Returns (exit code, stdout + stderr)."""
        script, out = load_script(), io.StringIO()
        for name, value in constants.items():
            setattr(script, name, value)
        with mock.patch.object(sys, "argv", [SCRIPT, "--check", *args]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            return script.main(), out.getvalue()

    def test_a_rule_that_does_not_compile_exits_1(self):
        cases = {"ARCH-999: not an ID in the catalog": ("phparkitect", "kanon-phparkitect.php", ("ARCH-999",)),
                 "ARCH-014: has no PHPStan check": ("phpstan", "kanon-phpstan.neon", ("ARCH-014",))}
        for message, target in cases.items():
            with self.subTest(message):
                code, output = self.main(TARGETS=(target,))
                self.assertEqual(1, code, output)
                self.assertIn(message, output)

    def test_a_compiler_that_does_not_finish_exits_2(self):
        cases = {"killed": "kill -9 $$",
                 "crashed": "echo 'Error: Cannot find module' >&2; exit 1",
                 "crashed after it printed": "echo current; exit 3",
                 "usage error after a file that differs": 'if [ "$2" = phparkitect ]; then echo differs; exit 1; fi; exit 2'}
        for name, compiler in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                fake_node(tmp, "24.2.0", compiler)
                with mock.patch.dict(os.environ, {"PATH": tmp + os.pathsep + os.environ["PATH"]}):
                    code, output = self.main()
                self.assertEqual(2, code, output)
                self.assertIn("error: the compiler", output)

    def test_an_unexpected_error_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, output = self.main(MANIFEST=os.path.join(tmp, "nowhere.json"))
        self.assertEqual(2, code, output)
        self.assertIn("nowhere.json", output)

    def test_a_folder_that_does_not_exist_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, output = self.main("--dir", os.path.join(tmp, "nowhere"))
        self.assertEqual(2, code, output)
        self.assertIn("nowhere is not a folder", output)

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
