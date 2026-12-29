#!/usr/bin/env python3
"""Write or check template/kanon-phparkitect.php, template/kanon-phpstan.neon and template/kanon-phpstan-rules.php.

The three files are the output of kanon-compile at the commit pinned in template/scripts/rules-manifest.json.
Never edit them by hand. This script holds the rule list and the compile command; the tests and the README
point here.

Usage: python3 scripts/compile-kanon-checks.py [--check] [--dir <folder>] [--skills <checkout>]
  (no flag)   rewrite the files from the pinned commit
  --check     write nothing, exit 1 when a file is missing or differs from what the pin compiles to
  --dir       folder that holds the three files, default template/
  --skills    git checkout of the Kanon source repository; KANON_SKILLS_DIR works too. It is used only when it
              has the pinned commit, otherwise the script uses template/.cache/codyssey-skills and fetches the
              commit into it when it is not there yet.

Needs git, Node 22.18 or a later 22.x, or Node 24.2 or newer (the compiler uses import.meta.main, which 23.x,
24.0 and 24.1 lack) and, when neither a checkout nor the cache has the pin, the network. The compiler is run from a
`git archive` of the pin in a temp folder, never from a working tree.

Exit codes:
  0  the three files are what the pin compiles to (with --check), or were written
  1  a file differs, is missing or does not compile, for example an unknown rule ID or a rule with no verified check.
     The compiler also exits 1 for an error of its own that it reports, such as a file it cannot read or write
  2  the check could not run: no git, no Node, a wrong Node version, a pinned commit that cannot be obtained, a --dir
     that is not a folder, wrong arguments, a compiler that ended without a result, or an unexpected error in this
     script. 2 wins over 1."""
import argparse, importlib.util, json, os, re, shutil, subprocess, sys, tempfile, traceback

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TEMPLATE = os.path.join(REPO, "template")
SYNC = os.path.join(TEMPLATE, "scripts", "sync-rules.py")
MANIFEST = os.path.join(TEMPLATE, "scripts", "rules-manifest.json")
COMPILE = "kanon/kanon-compile/scripts/compile.mjs"
STACK = "laravel"
NODE_RULE = "Node 22.18 or a later 22.x, or Node 24.2 or newer"

# The rule list: one entry per generated file. Change it here and regenerate.
TARGETS = (
    ("phparkitect", "kanon-phparkitect.php", ("ARCH-014", "INT-008", "MD-010")),
    ("phpstan", "kanon-phpstan.neon", ("AUTH-004", "AUTH-005", "AUTH-006", "HTTP-004", "HTTP-009", "HTTP-015", "HTTP-018",
                                       "MD-001", "MD-002", "MD-004", "MD-008", "MD-012", "MD-017", "MD-022", "MD-032",
                                       "PERF-003", "PERS-001", "PERS-009", "PHP-002")),
)
# Values for the parameters of those rules (kanon/kanon-compile/phparkitect.json, "params"). The template names its
# domain events *Event (ClassShapeRules), so MD-022 reads that pattern.
PARAMS = {"event_class_names": ["*Event"]}


class Unavailable(Exception):
    pass


def load_sync():
    spec = importlib.util.spec_from_file_location("sync_rules", SYNC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_node():
    node = shutil.which("node")
    if not node:
        raise Unavailable(f"node is not installed. kanon-compile needs {NODE_RULE}.")
    out = subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()
    m = re.match(r"v(\d+)\.(\d+)", out)
    version = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    if not ((22, 18) <= version < (23, 0) or version >= (24, 2)):
        raise Unavailable(f"node {out or '?'} is not supported. kanon-compile needs {NODE_RULE}.")
    return node


def source_repo(sync, commit, given):
    """A checkout that has the pin: the given one, else the shallow-fetch cache of sync-rules.py."""
    if given and sync.has_commit(os.path.abspath(given), commit):
        return os.path.abspath(given)
    if given:
        print(f"note: {given} does not have the pinned commit {commit[:12]}; using {sync.CACHE} instead", file=sys.stderr)
    if not sync.has_commit(sync.CACHE, commit) or not os.path.isdir(os.path.join(sync.CACHE, ".git")):
        try:
            sync.fetch(commit)
        except subprocess.CalledProcessError as e:
            raise Unavailable(f"cannot fetch {commit} from {sync.SKILLS_URL} (network needed): "
                              f"{e.stderr.decode('utf-8', 'replace').strip()}")
    return sync.CACHE


def run(check, directory, given):
    if not os.path.isdir(directory):
        raise Unavailable(f"{directory} is not a folder.")
    node = check_node()
    if not shutil.which("git"):
        raise Unavailable("git is not installed.")
    sync = load_sync()
    with open(MANIFEST, encoding="utf-8") as f:
        commit = json.load(f)["source"]["commit"]
    repo = source_repo(sync, commit, given)
    status = 0
    with tempfile.TemporaryDirectory() as tmp:
        archive = subprocess.run(["git", "archive", commit, "kanon"], cwd=repo, capture_output=True)
        if archive.returncode != 0:
            raise Unavailable(f"git archive {commit} failed in {repo}: {archive.stderr.decode('utf-8', 'replace')}")
        src = os.path.join(tmp, "src")
        os.makedirs(src)
        subprocess.run(["tar", "-x", "-C", src], input=archive.stdout, check=True)
        params = os.path.join(tmp, "params.json")
        with open(params, "w", encoding="utf-8") as f:
            json.dump(PARAMS, f)
        for tool, name, rules in TARGETS:
            out = os.path.join(os.path.abspath(directory), name)
            cmd = [node, os.path.join(src, COMPILE), tool, "--stack", STACK, "--params", params,
                   "--out", out, "--only", ",".join(rules)]
            if check:
                cmd.append("--check")
            r = subprocess.run(cmd, capture_output=True, text=True)
            sys.stdout.write(r.stdout)
            sys.stderr.write(r.stderr)
            # compile.mjs prints its verdict on stdout; without one, exit 1 is Node failing before or inside it
            if r.returncode not in (0, 1) or not r.stdout:
                raise Unavailable(f"the compiler ended with exit code {r.returncode} and no verdict on {name}.")
            status = status or r.returncode
    return status


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dir", default=TEMPLATE)
    ap.add_argument("--skills", default=os.environ.get("KANON_SKILLS_DIR"))
    args = ap.parse_args()
    try:
        return run(args.check, args.dir, args.skills)
    except Unavailable as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except Exception:  # Python would exit 1, which means a file differs
        traceback.print_exc()
        return 2


if __name__ == "__main__":
    sys.exit(main())
