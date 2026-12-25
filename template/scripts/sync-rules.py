#!/usr/bin/env python3
"""Keep .ai/rules/ and the Kanon skills in .claude/skills/ in line with one pinned commit of the public Kanon source repository.

Each rule copy is a `paths:` frontmatter block, a blank line, then the bytes of its source file. A skill
file is a byte-identical copy of its source file. scripts/rules-manifest.json records the pinned commit
(source.commit), for every rule copy its file name, source path, globs and the sha256 of the source file, and
under `skills` the stack name (the only hand-written input) and the sha256 of every skill file. The skill set
is resolved from playbooks/scripts/stack-sets.json at the pinned commit: the stack's skills and siblings,
without tests/ and fixtures/ folders and *.test.mjs files. Sources are read from git objects at the pinned
commit, so the working tree of a checkout never leaks in. The script
finds its repository root as its own scripts/.., so it works the same at the template root (run
it as template/scripts/sync-rules.py) and in a generated product (scripts/sync-rules.py).

    python3 scripts/sync-rules.py                   restore the copies from the pinned commit
    python3 scripts/sync-rules.py --check           offline: copies match the manifest, no stray files
    python3 scripts/sync-rules.py --update          move the pin, rewrite copies and manifest: to the newest main
                                                    when it fetches, to the HEAD of the checkout when --skills or
                                                    KANON_SKILLS_DIR is given; a file that left the skill set is
                                                    deleted when it is unedited
    python3 scripts/sync-rules.py --update --ref <rev>   move the pin to <rev> (over the network: a full sha or a branch)

Pin only a commit that is on main of the Kanon source repository, because a product fetches the pin from there.
To add a rule copy, add its file, source and paths to the manifest, run --update --ref <the pinned sha>
(so the pin does not move) and add a row to .ai/rules/index.md. Only the top-level folders the manifest names under `skills` are managed: --check
reports a missing, changed or extra file in them, and every other folder in .claude/skills/ is the product's own.

Files named local-*.md in .ai/rules/ belong to the product: --check ignores them and a sync
never touches them.

Source of the references, first match wins:
    --skills <dir>, then the KANON_SKILLS_DIR environment variable (both: a git checkout of the
    Kanon source repository), then a shallow fetch into .cache/codyssey-skills (needs network).
With a checkout, --check also compares every copy with its source at the pinned commit; a checkout
without the pinned commit makes --check fail, it does not fall back to the offline check."""
import argparse, hashlib, json, os, subprocess, sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MANIFEST = os.path.join(REPO, "scripts", "rules-manifest.json")
RULES = os.path.join(REPO, ".ai", "rules")
SKILLS = os.path.join(REPO, ".claude", "skills")
STACK_SETS = "playbooks/scripts/stack-sets.json"
CACHE = os.path.join(REPO, ".cache/codyssey-skills")
SKILLS_URL = "https://github.com/codysseydev/codyssey-skills"


def render(paths, body):
    head = "---\npaths:\n" + "".join(f'  - "{p}"\n' for p in paths) + "---\n\n"
    return head.encode("utf-8") + body


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True).stdout


def has_commit(repo, commit):
    return os.path.isdir(repo) and subprocess.run(
        ["git", "cat-file", "-e", commit + "^{commit}"], cwd=repo, capture_output=True).returncode == 0


def load_manifest(path=MANIFEST):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def copies(doc, rules_dir=RULES, skills_dir=SKILLS):
    """Every copy the manifest lists: (name, folder, header, source path, recorded sha256)."""
    rules = [(r["file"], rules_dir, render(r["paths"], b""), r["source"], r.get("sha256")) for r in doc["rules"]]
    skills = [(n, skills_dir, b"", "kanon/" + n, h) for n, h in doc.get("skills", {}).get("files", {}).items()]
    return rules + skills


def strays(rules_dir, skills_dir, doc):
    known = {r["file"] for r in doc["rules"]} | {"index.md"}
    names = sorted(os.listdir(rules_dir)) if os.path.isdir(rules_dir) else []
    found = [f"{n}: in .ai/rules/ but not in the manifest" for n in names
             if n not in known and not (n.startswith("local-") and n.endswith(".md"))]
    files = doc.get("skills", {}).get("files", {})
    for folder in sorted({n.split("/")[0] for n in files}):
        for base, _, names in os.walk(os.path.join(skills_dir, folder)):
            for n in sorted(names):
                rel = os.path.relpath(os.path.join(base, n), skills_dir).replace(os.sep, "/")
                if rel not in files and n != ".DS_Store":
                    found.append(f"{rel}: in .claude/skills/ but not in the manifest")
    return found


def check(rules_dir=RULES, skills_dir=SKILLS, manifest=None):
    """Offline, no git. Returns the problems: a copy that is missing or differs from the manifest, a stray file."""
    doc = load_manifest() if manifest is None else manifest
    problems = []
    for name, base, head, _, want in copies(doc, rules_dir, skills_dir):
        target = os.path.join(base, name)
        if not os.path.isfile(target):
            problems.append(f"{name}: missing")
            continue
        data = read_bytes(target)
        if not data.startswith(head):
            problems.append(f"{name}: paths header differs from the manifest paths")
        elif sha256(data[len(head):]) != want:
            problems.append(f"{name}: differs from the manifest sha256")
    return problems + strays(rules_dir, skills_dir, doc)


def set_folders(stacks, name):
    entry = stacks[name]
    inherited = set_folders(stacks, entry["extends"]) if entry.get("extends") else []
    return list(dict.fromkeys(inherited + entry.get("skills", []) + entry.get("siblings", [])))


def resolve(repo, commit, stack):
    """The skill files of `stack` at `commit`, as sorted names relative to .claude/skills/. Returns (names, problems)."""
    try:
        sets = json.loads(git("show", f"{commit}:{STACK_SETS}", cwd=repo))
    except subprocess.CalledProcessError:
        return [], [f"{STACK_SETS} not found at {commit[:12]}"]
    if stack not in sets["stacks"]:
        return [], [f"stack {stack} is not in {STACK_SETS} at {commit[:12]} (known: {', '.join(sets['stacks'])})"]
    skip = {"dirs": [], "suffixes": [], **sets.get("exclude", {})}
    names, problems = [], []
    for folder in set_folders(sets["stacks"], stack):
        listed = git("ls-tree", "-r", "-z", "--name-only", commit, f"kanon/{folder}/", cwd=repo).decode().split("\0")
        found = [p[len("kanon/"):] for p in listed if p]
        if not found:
            problems.append(f"skill {folder}: no files at kanon/{folder}/ at {commit[:12]}")
        for name in found:
            inside = name[len(folder) + 1:]
            if not (set(inside.split("/")[:-1]) & set(skip["dirs"]) or inside.endswith(tuple(skip["suffixes"]))):
                names.append(name)
    return sorted(names), problems


def source_problems(repo, rules_dir=RULES, skills_dir=SKILLS, manifest=None):
    """Compares every copy with its source at the pinned commit and the manifest with the stack set.
    `repo` is a git checkout that has the commit."""
    doc = load_manifest() if manifest is None else manifest
    commit = doc["source"]["commit"]
    problems = []
    for name, base, head, source, _ in copies(doc, rules_dir, skills_dir):
        try:
            body = git("show", f"{commit}:{source}", cwd=repo)
        except subprocess.CalledProcessError:
            problems.append(f"{name}: source {source} not found at {commit[:12]}")
            continue
        target = os.path.join(base, name)
        if os.path.isfile(target) and read_bytes(target) != head + body:
            problems.append(f"{name}: differs from {source} at {commit[:12]}")
    if "skills" in doc:
        stack = doc["skills"]["stack"]
        names, more = resolve(repo, commit, stack)
        have = set(doc["skills"].get("files", {}))
        problems += more + [f"{n}: in the {stack} set at the pin but not in the manifest" for n in sorted(set(names) - have)]
        if not more:
            problems += [f"{n}: in the manifest but not in the {stack} set at the pin" for n in sorted(have - set(names))]
    return problems


def remove_copy(base, name, digest):
    """Deletes a copy that left the set when it is still as synced. Returns (note, problem)."""
    path = os.path.join(base, name)
    if not os.path.isfile(path):
        return None, None
    if sha256(read_bytes(path)) != digest:
        return None, f"{name}: left the skill set but was edited, kept"
    os.remove(path)
    folder = os.path.dirname(path)
    while folder != base and not os.listdir(folder):
        os.rmdir(folder)
        folder = os.path.dirname(folder)
    return "removed " + name, None


def sync(repo, commit, rules_dir=RULES, skills_dir=SKILLS, manifest_path=MANIFEST, update=False):
    """Writes the copies from `commit` of the source checkout. Returns (notes, problems).
    Without `update` the manifest is only read, and a source must hash as it records.
    With `update` the pin, the skill set and the hashes are rewritten, and nothing is written when a source,
    the stack-set file or the stack is missing."""
    doc = load_manifest(manifest_path)
    old = dict(doc.get("skills", {}).get("files", {}))
    problems, bodies = [], {}
    if update and "skills" in doc:
        names, problems = resolve(repo, commit, doc["skills"]["stack"])
        doc["skills"]["files"] = dict.fromkeys(names)
    for name, base, head, source, want in copies(doc, rules_dir, skills_dir):
        try:
            body = git("show", f"{commit}:{source}", cwd=repo)
        except subprocess.CalledProcessError:
            problems.append(f"{name}: source {source} not found at {commit[:12]}")
            continue
        if not update and sha256(body) != want:
            problems.append(f"{name}: {source} at {commit[:12]} does not match the manifest sha256")
            continue
        bodies[name] = body
    if update and problems:
        return [], problems
    notes = []
    for name, base, head, _, _ in copies(doc, rules_dir, skills_dir):
        target = os.path.join(base, name)
        if name in bodies and (not os.path.isfile(target) or read_bytes(target) != head + bodies[name]):
            write_bytes(target, head + bodies[name])
            notes.append("updated " + name)
    if update:
        for rule in doc["rules"]:
            rule["sha256"] = sha256(bodies[rule["file"]])
        if "skills" in doc:
            files = doc["skills"]["files"]
            doc["skills"]["files"] = {n: sha256(bodies[n]) for n in sorted(files)}
            for name in sorted(set(old) - set(files)):
                note, problem = remove_copy(skills_dir, name, old[name])
                notes += [note] if note else []
                problems += [problem] if problem else []
        doc["source"]["commit"] = commit
        text = (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        if read_bytes(manifest_path) != text:
            write_bytes(manifest_path, text)
            notes.append(f"manifest pinned at {commit}")
    return notes, problems + strays(rules_dir, skills_dir, doc)


def fetch(ref):
    """Shallow-fetches `ref` from the public source repository into the cache. Returns the commit sha."""
    if not os.path.isdir(os.path.join(CACHE, ".git")):
        os.makedirs(CACHE, exist_ok=True)
        git("init", "--quiet", cwd=CACHE)
    git("fetch", "--quiet", "--depth", "1", SKILLS_URL, ref, cwd=CACHE)
    return git("rev-parse", "FETCH_HEAD^{commit}", cwd=CACHE).decode().strip()


def counts(doc):
    return f"{len(doc['rules'])} rule copies and {len(doc.get('skills', {}).get('files', {}))} skill files"


def fail(message):
    print(message, file=sys.stderr)
    return 1


def run(args):
    doc = load_manifest()
    pin = doc["source"]["commit"]
    given = args.skills or os.environ.get("KANON_SKILLS_DIR")
    repo = os.path.abspath(given) if given else CACHE
    if given and not args.update and not has_commit(repo, pin):
        return fail(f"{repo} is not a git checkout that has the pinned commit {pin}. "
                    "Fetch it there, or run without --skills and KANON_SKILLS_DIR.")
    if args.check:
        problems = check(manifest=doc)
        if given:
            problems += source_problems(repo, manifest=doc)
        if problems:
            return fail("\n".join(["Copies drifted. Run: python3 scripts/sync-rules.py", *problems]))
        if given:
            print(f"{counts(doc)} match {doc['source']['repository']} at {pin[:12]}.")
        else:
            print(f"{counts(doc)} match the manifest, pinned at {doc['source']['repository']} {pin[:12]}.")
        return 0
    if args.update:
        if not given:
            commit = fetch(args.ref or "main")
        elif os.path.isdir(repo):
            commit = git("rev-parse", "--verify", (args.ref or "HEAD") + "^{commit}", cwd=repo).decode().strip()
        else:
            return fail(f"{repo} is not a git checkout.")
    else:
        commit = pin
        if not given and not (os.path.isdir(os.path.join(CACHE, ".git")) and has_commit(CACHE, pin)):
            fetch(pin)
    notes, problems = sync(repo, commit, update=args.update)
    for note in notes:
        print(note)
    if problems:
        return fail("\n".join("WARNING " + p for p in problems))
    print(f"{counts(load_manifest())} in line with {doc['source']['repository']} at {commit[:12]}.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="write nothing, exit 1 when a copy drifted")
    mode.add_argument("--update", action="store_true", help="move the pin, rewrite copies and manifest")
    ap.add_argument("--ref", help="with --update: the revision to pin; default main, or HEAD of the checkout")
    ap.add_argument("--skills", help="path to a git checkout of the Kanon source repository")
    args = ap.parse_args(argv)
    if args.ref and not args.update:
        ap.error("--ref needs --update")
    try:
        return run(args)
    except subprocess.CalledProcessError as e:
        return fail(f"git {' '.join(e.cmd[1:])} failed: {e.stderr.decode('utf-8', 'replace').strip()}")


if __name__ == "__main__":
    sys.exit(main())
