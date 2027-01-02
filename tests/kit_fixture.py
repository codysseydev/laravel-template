"""Creates products with the test-only features of tests/fixtures/kit. Imported by every test module that needs them.

A normal user has no way to name another kit or to choose a hidden feature: the script takes both only as arguments of
main(), so these products are created inside the test process."""
import contextlib, importlib.util, io, os
from typing import NamedTuple

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEST_KIT = os.path.join(REPO, "tests", "fixtures", "kit")

spec = importlib.util.spec_from_file_location("new_repo", os.path.join(REPO, "scripts", "new-repo.py"))
new_repo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(new_repo)


class Run(NamedTuple):
    code: int
    out: str
    err: str


def create(target, *extra, kit=TEST_KIT, allow_hidden=False, name="Sample Product", slug="sample-product"):
    """Runs main() of scripts/new-repo.py with the given kit."""
    argv = ["--name", name, "--slug", slug, "--pitch", "One line.", "--target", target, "--date", "2026-11-19", *extra]
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = new_repo.main(argv, kit=kit, allow_hidden=allow_hidden)
        except SystemExit as e:  # argparse leaves this way
            code = e.code
    return Run(code, out.getvalue(), err.getvalue())
