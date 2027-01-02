#!/usr/bin/env python3
"""Create a product repository from the Laravel template.

Usage: python3 scripts/new-repo.py --name "Sample Product" --slug sample-product \\
           --pitch "One line." --target <dir> [--namespace SampleProduct] \\
           [--features default,<feature>] [--modules Orders,Billing] \\
           [--date YYYY-MM-DD] [--no-git]
Exit code: 2 on bad input or a leftover token, otherwise 0."""
import argparse, datetime, hashlib, json, os, re, shutil, subprocess, sys
from typing import NamedTuple

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEMPLATE = os.path.join(REPO, "template")
MODULE_TEMPLATE = os.path.join(REPO, "module-template")
KIT = os.path.join(REPO, "kit")

TOKEN_RE = re.compile(r"\{\{[A-Z][A-Z0-9_]*\}\}")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
STUDLY_RE = re.compile(r"^[A-Z][A-Za-z0-9]*$")
RESERVED = {"Framework", "Tests", "Tools", "Illuminate", "App", "Database"}
SAMPLE_MODULE = "Health"
NOTHING_TO_CHOOSE = "no feature can be chosen yet"


class InputError(Exception):
    pass


class Feature(NamedTuple):
    name: str
    needs: list
    default: bool
    files: str
    modules: list


def studly(text):
    return "".join(part[:1].upper() + part[1:] for part in re.split(r"[^A-Za-z0-9]+", text) if part)


def substitute(text, tokens):
    for key, value in tokens.items():
        text = text.replace(key, value)
    return text


USE_LINE_RE = re.compile(r"^use (?:(function|const) )?([A-Za-z0-9_\\]+(?: as [A-Za-z0-9_]+)?);$")
IMPORT_TYPE_ORDER = {"const": 0, None: 1, "function": 2}


def sort_imports(text):
    """Re-sort each top-level `use` block the way Pint's ordered_imports does.

    Matches the laravel preset used by pint.json: sort_algorithm alpha, imports_order
    const, class, function. Names compare case-insensitively with backslashes treated as
    spaces. A block is a run of top-level single-import `use` lines; blank lines inside
    the run keep their positions, only the statements move. Checked against
    friendsofphp/php-cs-fixer OrderedImportsFixer as bundled in laravel/pint 1.32.3."""
    lines = text.split("\n")
    out = list(lines)
    i = 0
    while i < len(lines):
        if not USE_LINE_RE.match(lines[i]):
            i += 1
            continue
        slots = []
        j = i
        while j < len(lines) and (USE_LINE_RE.match(lines[j]) or (lines[j] == "" and _use_follows(lines, j))):
            if USE_LINE_RE.match(lines[j]):
                slots.append(j)
            j += 1
        statements = [lines[k] for k in slots]
        statements.sort(key=_import_sort_key)
        for slot, statement in zip(slots, statements):
            out[slot] = statement
        i = j
    return "\n".join(out)


def _use_follows(lines, index):
    while index < len(lines) and lines[index] == "":
        index += 1
    return index < len(lines) and USE_LINE_RE.match(lines[index]) is not None


def _import_sort_key(line):
    kind, name = USE_LINE_RE.match(line).groups()
    return IMPORT_TYPE_ORDER[kind], name.replace("\\", " ").lower()


def substitute_file_text(name, text, tokens):
    """JSON files get JSON-escaped values, so a quote in the pitch cannot break them."""
    if not name.endswith(".json"):
        return substitute(text, tokens)
    escaped = {k: json.dumps(v, ensure_ascii=False)[1:-1] for k, v in tokens.items()}
    return substitute(text, escaped)


def copy_tree(source, target, tokens):
    for root, dirs, files in os.walk(source):
        dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".cache"))
        rel_root = os.path.relpath(root, source)
        dest_root = target if rel_root == "." else os.path.join(target, substitute(rel_root, tokens))
        os.makedirs(dest_root, exist_ok=True)
        for name in sorted(dirs):
            # os.walk lists a link to a folder under dirs and does not follow it.
            src = os.path.join(root, name)
            if os.path.islink(src):
                os.symlink(os.readlink(src), os.path.join(dest_root, substitute(name, tokens)))
        for name in sorted(files):
            src = os.path.join(root, name)
            dest = os.path.join(dest_root, substitute(name, tokens))
            try:
                with open(src, encoding="utf-8") as f:
                    text = f.read()
            except UnicodeDecodeError:
                shutil.copy2(src, dest)
                continue
            result = substitute_file_text(name, text, tokens)
            if name.endswith(".php"):
                result = sort_imports(result)
            with open(dest, "w", encoding="utf-8") as f:
                f.write(result)
            shutil.copymode(src, dest)


def add_modules_to_list(target, modules):
    path = os.path.join(target, "modules.php")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    pattern = re.compile(r"(    'modules' => \[\n(?:        '[A-Za-z0-9]+',\n)*)(    \],)")
    if not pattern.search(text):
        raise InputError("modules.php in the template has an unexpected shape")
    lines = "".join(f"        '{m}',\n" for m in modules)
    with open(path, "w", encoding="utf-8") as f:
        f.write(pattern.sub(lambda m: m.group(1) + lines + m.group(2), text, count=1))


def content_hash(composer):
    """Composer's lock content-hash: md5 of the JSON of the keys that affect resolution."""
    keys = ["name", "version", "require", "require-dev", "conflict", "replace", "provide",
            "minimum-stability", "prefer-stable", "repositories", "extra"]
    relevant = {k: composer[k] for k in keys if k in composer}
    platform = composer.get("config", {}).get("platform")
    if platform:
        relevant["config"] = {"platform": platform}
    encoded = json.dumps(dict(sorted(relevant.items())), separators=(",", ":"))
    return hashlib.md5(encoded.replace("/", "\\/").encode("utf-8")).hexdigest()


def refresh_lock_hash(target):
    lock_path = os.path.join(target, "composer.lock")
    if not os.path.isfile(lock_path):
        return
    with open(os.path.join(target, "composer.json"), encoding="utf-8") as f:
        composer = json.load(f)
    with open(lock_path, encoding="utf-8") as f:
        lock = f.read()
    new = re.sub(r'("content-hash": ")[0-9a-f]+(")', lambda m: m.group(1) + content_hash(composer) + m.group(2), lock, count=1)
    with open(lock_path, "w", encoding="utf-8") as f:
        f.write(new)


def leftover_tokens(target):
    found = []
    for root, dirs, files in os.walk(target):
        dirs[:] = [d for d in dirs if d not in (".git", "vendor", "node_modules", ".cache")]
        for name in dirs + files:
            if TOKEN_RE.search(name):
                found.append(os.path.relpath(os.path.join(root, name), target))
        for name in files:
            path = os.path.join(root, name)
            try:
                with open(path, encoding="utf-8") as f:
                    if TOKEN_RE.search(f.read()):
                        found.append(os.path.relpath(path, target))
            except UnicodeDecodeError:
                pass
    return sorted(set(found))


def parse_modules(raw, namespace):
    if not raw:
        return []
    modules = []
    for item in (part.strip() for part in raw.split(",")):
        if not STUDLY_RE.match(item):
            raise InputError(f"module name {item!r} must be StudlyCase letters and digits")
        if item in RESERVED or item == SAMPLE_MODULE:
            raise InputError(f"module name {item!r} is reserved or already in the template")
        if item.lower() in (m.lower() for m in modules):
            raise InputError(f"module name {item!r} is listed twice")
        modules.append(item)
    return modules


def subfolders(path):
    return sorted(name for name in os.listdir(path) if os.path.isdir(os.path.join(path, name)))


def load_kit(folder):
    """The features by name, sorted. See kit/README.md for the layout of a feature."""
    kit = {}
    for name in subfolders(folder):
        with open(os.path.join(folder, name, "feature.json"), encoding="utf-8") as f:
            about = json.load(f)
        files = os.path.join(folder, name, "files")
        modules = os.path.join(files, "{{PRODUCT_NAMESPACE}}")
        kit[name] = Feature(name, about["needs"], about["default"], files,
                            subfolders(modules) if os.path.isdir(modules) else [])
    return kit


def with_needs(names, kit):
    """The names and everything they need, each one after what it needs."""
    seen, ordered = set(), []

    def visit(name):
        if name not in seen:
            seen.add(name)
            for needed in kit[name].needs:
                visit(needed)
            ordered.append(name)

    for name in names:
        visit(name)
    return ordered


def parse_features(raw, folder):
    """The selected features, and for each one that was added the names of the features that need it."""
    if raw is None:
        return [], {}
    kit = load_kit(folder)
    names = [part.strip() for part in raw.split(",")]
    if "" in names:
        raise InputError("--features is empty or has an empty name in it")
    chosen = set()
    for name in names:
        if names.count(name) > 1:
            raise InputError(f"feature {name!r} is listed twice")
        if name == "default":
            defaults = {f.name for f in kit.values() if f.default}
            if not defaults:
                reason = "no feature is in the default set yet" if kit else NOTHING_TO_CHOOSE
                raise InputError(f"--features default: {reason}")
            chosen |= defaults
        elif name in kit:
            chosen.add(name)
        else:
            choices = f"choose from {', '.join(kit)}" if kit else NOTHING_TO_CHOOSE
            raise InputError(f"unknown feature {name!r}: {choices}")
    # Ordered over the whole kit, so the same set gives the same product however it was typed.
    selected = set(with_needs(chosen, kit))
    features = [kit[name] for name in with_needs(kit, kit) if name in selected]
    added = {f.name: [other.name for other in features if f.name in other.needs]
             for f in features if f.name not in chosen}
    return features, added


def refuse_feature_modules(modules, features):
    # Ignores case, because Notes and NOTES are one folder on a Mac.
    for module in modules:
        for feature in features:
            if module.lower() in (m.lower() for m in feature.modules):
                raise InputError(f"module name {module!r} is already used by the feature {feature.name!r}")


def validate(args, kit):
    if not args.name.strip() or any(c in args.name for c in '"\\$\n\r'):
        raise InputError("--name must be non-empty and contain no double quote, backslash, dollar sign or newline")
    if not SLUG_RE.match(args.slug):
        raise InputError("--slug must be lowercase letters, digits and hyphens, for example sample-product")
    if "\n" in args.pitch or "\r" in args.pitch:
        raise InputError("--pitch must be one line")
    try:
        datetime.date.fromisoformat(args.date)
    except ValueError:
        raise InputError(f"--date must be YYYY-MM-DD, got {args.date!r}")
    namespace = args.namespace or studly(args.name)
    if not STUDLY_RE.match(namespace) or namespace in RESERVED:
        raise InputError(f"namespace {namespace!r} must be StudlyCase letters and digits and not reserved; pass --namespace")
    modules = parse_modules(args.modules, namespace)
    features, added = parse_features(args.features, kit)
    refuse_feature_modules(modules, features)
    return namespace, modules, features, added


def main(argv=None, kit=KIT):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--name", required=True, help="product name, e.g. 'Sample Product'")
    ap.add_argument("--slug", required=True, help="product slug, e.g. sample-product")
    ap.add_argument("--pitch", required=True, help="one-line product pitch")
    ap.add_argument("--target", required=True, help="directory to create the repository in")
    ap.add_argument("--namespace", help="PHP namespace and folder for the product modules, default StudlyCase of --name")
    ap.add_argument("--features", help="comma-separated kit features to add with the ones they need, or default for the default set")
    ap.add_argument("--modules", help="comma-separated module names to scaffold, e.g. Orders,Billing")
    ap.add_argument("--date", default=datetime.date.today().isoformat(), help="YYYY-MM-DD, default today")
    ap.add_argument("--no-git", action="store_true", help="skip git init and the first commit")
    args = ap.parse_args(argv)

    try:
        namespace, modules, features, added = validate(args, kit)
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    target = os.path.abspath(args.target)
    if os.path.exists(target) and (not os.path.isdir(target) or os.listdir(target)):
        print(f"error: {target} exists and is not an empty directory; refusing to write into it", file=sys.stderr)
        return 2

    tokens = {"{{PRODUCT_NAME}}": args.name, "{{PRODUCT_SLUG}}": args.slug,
              "{{PRODUCT_PITCH}}": args.pitch, "{{PRODUCT_NAMESPACE}}": namespace,
              "{{DATE}}": args.date}
    os.makedirs(target, exist_ok=True)
    copy_tree(TEMPLATE, target, tokens)
    for feature in features:
        copy_tree(feature.files, target, tokens)
    for module in modules:
        module_tokens = {**tokens, "{{MODULE}}": module, "{{MODULE_LOWER}}": module.lower()}
        copy_tree(MODULE_TEMPLATE, target, module_tokens)
    # Two features may bring files of one module. The list names it once.
    modules = [*dict.fromkeys(m for feature in features for m in feature.modules), *modules]
    if modules:
        add_modules_to_list(target, modules)
    refresh_lock_hash(target)

    left = leftover_tokens(target)
    if left:
        print("error: unreplaced {{ tokens remain in:", file=sys.stderr)
        for rel in left:
            print(f"  {rel}", file=sys.stderr)
        return 2

    if not args.no_git:
        def git(*a):
            subprocess.run(["git", *a], cwd=target, check=True, stdout=subprocess.DEVNULL)
        git("init", "-b", "main")
        git("add", "-A")
        git("commit", "-m", f"Create the {args.name} repo from the Laravel template")

    print(f"Created {target}")
    if features:
        print(f"Features: {', '.join(feature.name for feature in features)}")
    if added:
        print("Added: " + ", ".join(f"{name} (needed by {', '.join(by)})" for name, by in added.items()))
    print(f"Modules: {', '.join([SAMPLE_MODULE, *modules])}")
    print("Next: run the setup and check commands in .factory/recipe.yml")
    return 0


if __name__ == "__main__":
    sys.exit(main())
