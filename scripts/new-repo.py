#!/usr/bin/env python3
"""Create a product repository from the Laravel template.

Usage: python3 scripts/new-repo.py --name "Sample Product" --slug sample-product \\
           --pitch "One line." --target <dir> [--namespace SampleProduct] \\
           [--features default,<feature>] [--modules Orders,Billing] \\
           [--date YYYY-MM-DD] [--no-git]
Exit code: 2 on bad input or a leftover token, otherwise 0."""
import argparse, datetime, hashlib, itertools, json, os, re, shutil, subprocess, sys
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
SKIPPED_FOLDERS = ("__pycache__", ".cache")


class InputError(Exception):
    pass


class Change(NamedTuple):
    """One edit as changes.json has it. See kit/README.md."""
    kind: str  # after, before or replace
    anchor: str
    text: str
    whole_lines: bool


class Edit(NamedTuple):
    """A change found in the text of template/: `text` takes the place of start:end. An insertion has start == end."""
    feature: str
    anchor: str
    anchor_start: int
    start: int
    end: int
    whole_lines: bool
    text: str


class Feature(NamedTuple):
    name: str
    needs: list
    default: bool
    hidden: bool
    files: str
    modules: list
    changes: dict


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


def copied_paths(source):
    """The files that copy_tree writes from source, and the links to folders, with / in the paths. Without .DS_Store,
    which a Mac puts into any folder that somebody looks at."""
    files, links = [], []
    for root, dirs, names in os.walk(source):
        dirs[:] = [d for d in dirs if d not in SKIPPED_FOLDERS]
        files += [relative_path(os.path.join(root, name), source) for name in names if name != ".DS_Store"]
        links += [relative_path(os.path.join(root, name), source) for name in dirs if os.path.islink(os.path.join(root, name))]
    return sorted(files), sorted(links)


def relative_path(path, folder):
    return os.path.relpath(path, folder).replace(os.sep, "/")


def copy_tree(source, target, tokens, changed=None):
    """Copies source over target. `changed` has the new text, before the tokens are filled, of files that features change."""
    for root, dirs, files in os.walk(source):
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_FOLDERS)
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
            text = (changed or {}).get(relative_path(src, source), text)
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
        if item in RESERVED or item.lower() == SAMPLE_MODULE.lower():
            raise InputError(f"module name {item!r} is reserved or already in the template")
        if item.lower() in (m.lower() for m in modules):
            raise InputError(f"module name {item!r} is listed twice")
        modules.append(item)
    return modules


def subfolders(path):
    return sorted(name for name in os.listdir(path) if os.path.isdir(os.path.join(path, name)))


def refuse_repeated_keys(pairs):
    keys = [key for key, _ in pairs]
    for key in keys:
        if keys.count(key) > 1:
            raise InputError(f"the key {key!r} is there twice")
    return dict(pairs)


def read_json_object(path, shown):
    try:
        with open(path, encoding="utf-8") as f:
            about = json.load(f, object_pairs_hook=refuse_repeated_keys)
    except OSError as e:
        raise InputError(f"{shown}: cannot be read: {e.strerror}")
    except UnicodeDecodeError:
        raise InputError(f"{shown}: is not UTF-8")
    except json.JSONDecodeError as e:
        raise InputError(f"{shown}: is not valid JSON: {e}")
    except InputError as e:
        raise InputError(f"{shown}: {e}")
    if not isinstance(about, dict):
        raise InputError(f"{shown}: must be a JSON object")
    return about


def is_text_list(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


FEATURE_KEYS = {"needs": (is_text_list, "a list of feature names"),
                "default": (lambda value: isinstance(value, bool), "true or false"),
                "hidden": (lambda value: isinstance(value, bool), "true or false")}


def check_feature_json(about, shown):
    for key in about:
        if key not in FEATURE_KEYS:
            raise InputError(f"{shown}: unknown key {key!r}")
    for key, (is_valid, wanted) in FEATURE_KEYS.items():
        if key not in about:
            raise InputError(f"{shown}: the key {key!r} is missing")
        if not is_valid(about[key]):
            raise InputError(f"{shown}: {key!r} must be {wanted}")


CHANGE_KEYS = {"after": "add", "before": "add", "replace": "with"}


def parse_change(raw, where):
    kind = next((key for key in CHANGE_KEYS if key in raw), None) if isinstance(raw, dict) else None
    if kind is None or set(raw) != {kind, CHANGE_KEYS[kind]}:
        raise InputError(f"{where}: an edit has the keys 'after' and 'add', 'before' and 'add', or 'replace' and 'with', "
                         f"got {json.dumps(raw, ensure_ascii=False)}")
    anchor, value = raw[kind], raw[CHANGE_KEYS[kind]]
    if not isinstance(anchor, str) or not anchor:
        raise InputError(f"{where}: {kind!r} must be a text that is not empty")
    if not isinstance(value, str) and not is_text_list(value):
        raise InputError(f"{where}: {CHANGE_KEYS[kind]!r} must be a text or a list of lines")
    if kind != "replace" and not value:
        raise InputError(f"{where}: 'add' is empty")
    text = value if isinstance(value, str) else "\n".join(value)
    return Change(kind, anchor, text, kind != "replace" and isinstance(value, list))


def load_changes(path, shown):
    """The changes of a feature by shared file. A feature without changes.json has none."""
    if not os.path.lexists(path):
        return {}
    changes = read_json_object(path, shown)
    for shared, edits in changes.items():
        if not isinstance(edits, list):
            raise InputError(f"{shown}: {shared!r} must have a list of edits")
    return {shared: [parse_change(raw, f"{shown}: {shared}") for raw in edits] for shared, edits in changes.items()}


def load_kit(folder):
    """The features by name, sorted. See kit/README.md for the layout of a feature."""
    kit = {}
    for name in subfolders(folder):
        path, shown = os.path.join(folder, name), f"{os.path.basename(folder)}/{name}"
        about = read_json_object(os.path.join(path, "feature.json"), f"{shown}/feature.json")
        check_feature_json(about, f"{shown}/feature.json")
        files = os.path.join(path, "files")
        modules = os.path.join(files, "{{PRODUCT_NAMESPACE}}")
        kit[name] = Feature(name, about["needs"], about["default"], about["hidden"], files,
                            subfolders(modules) if os.path.isdir(modules) else [],
                            load_changes(os.path.join(path, "changes.json"), f"{shown}/changes.json"))
    for feature in kit.values():
        for needed in feature.needs:
            if needed not in kit:
                raise InputError(f"{os.path.basename(folder)}/{feature.name}/feature.json: needs {needed!r}, "
                                 "which is not a feature of the kit")
    return kit


def with_needs(names, kit):
    """The names and everything they need, each one after what it needs."""
    ordered = []

    def visit(name, path):
        if name in path:
            raise InputError(f"features need each other in a circle: {' -> '.join([*path[path.index(name):], name])}")
        if name not in ordered:
            for needed in kit[name].needs:
                visit(needed, [*path, name])
            ordered.append(name)

    for name in names:
        visit(name, [])
    return ordered


def parse_features(raw, folder, allow_hidden):
    """The selected features, and for each one that was added the names of the features that need it."""
    if raw is None:
        return [], {}
    kit = load_kit(folder)
    # Ordered over the whole kit, so the same set gives the same product however it was typed.
    in_order = with_needs(kit, kit)
    choices = [name for name in kit if allow_hidden or not any(kit[n].hidden for n in with_needs([name], kit))]
    names = [part.strip() for part in raw.split(",")]
    if "" in names:
        raise InputError("--features is empty or has an empty name in it")
    chosen = set()
    for name in names:
        if names.count(name) > 1:
            raise InputError(f"feature {name!r} is listed twice")
        if name == "default":
            defaults = {f.name for f in kit.values() if f.default and not f.hidden}
            if not defaults:
                reason = "no feature is in the default set yet" if choices else NOTHING_TO_CHOOSE
                raise InputError(f"--features default: {reason}")
            chosen |= defaults
        elif name in kit:
            chosen.add(name)
        else:
            reason = f"choose from {', '.join(choices)}" if choices else NOTHING_TO_CHOOSE
            raise InputError(f"unknown feature {name!r}: {reason}")
    selected = set(with_needs(chosen, kit))
    features = [kit[name] for name in in_order if name in selected]
    added = {f.name: [other.name for other in features if f.name in other.needs]
             for f in features if f.name not in chosen}
    for feature in features:
        if feature.hidden and not allow_hidden:
            by = f" (needed by {', '.join(added[feature.name])})" if feature.name in added else ""
            raise InputError(f"feature {feature.name!r} cannot be chosen yet{by}")
    return features, added


def refuse_taken_paths(features):
    """No two sources of the product may have one file. Ignores case, because two such paths are one file on a Mac."""
    found = [("template/", path) for path in itertools.chain(*copied_paths(TEMPLATE))]
    found += [(feature.name, path) for feature in features for path in itertools.chain(*copied_paths(feature.files))]
    taken = {}
    for owner, path in found:
        other, its_path = taken.setdefault(path.lower(), (owner, path))
        if other != owner:
            refuse_taken_path(other, its_path, owner, path)
    # A path below a link of template/ lands in the folder that the link names, and a file cannot be a folder too.
    for owner, path in found:
        parts = path.lower().split("/")
        for length in range(1, len(parts)):
            other, its_path = taken.get("/".join(parts[:length]), (owner, path))
            if other != owner:
                refuse_taken_path(other, its_path, owner, path)


def refuse_taken_path(other, its_path, owner, path):
    hint = ". A feature changes a file of template/ with changes.json" if "template/" in (other, owner) else ""
    raise InputError(f"{other!r} has {its_path} and {owner!r} has {path}, which cannot both be in the product{hint}")


def read_shared_file(path, shared_files, where):
    """The text of a file in template/ that a feature may change."""
    if path == "modules.php":
        raise InputError(f"{where}: modules.php cannot be changed, the script writes the modules into it")
    if path in ("composer.json", "composer.lock"):
        raise InputError(f"{where}: {path} cannot be changed, packages for single features are not supported yet")
    if path not in shared_files:
        raise InputError(f"{where}: {path} is not a file of template/. A new file goes in files/")
    try:
        with open(os.path.join(TEMPLATE, path), encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        raise InputError(f"{where}: {path} cannot be changed, it is not a text file")


def find_edit(change, feature, text, where):
    """Where the change goes in the text. Whole lines go between two lines, all other text goes next to the anchor."""
    start = text.find(change.anchor)
    if start == -1 or text.find(change.anchor, start + 1) != -1:
        times = "does not have the text" if start == -1 else "has more than once the text"
        raise InputError(f"{where} {times} {change.anchor!r}")
    end = start + len(change.anchor)
    if change.kind == "replace":
        return Edit(feature, change.anchor, start, start, end, False, change.text)
    if not change.whole_lines:
        point = end if change.kind == "after" else start
        return Edit(feature, change.anchor, start, point, point, False, change.text)
    # Every file of template/ ends with a line break. An anchor may end with one too.
    point = text.index("\n", end - 1) + 1 if change.kind == "after" else text.rfind("\n", 0, start) + 1
    return Edit(feature, change.anchor, start, point, point, True, change.text + "\n")


def conflict(path, one, other, reason):
    who = f"two edits of {one!r}" if one == other else f"{one!r} and {other!r}"
    return InputError(f"conflict in {path} between {who}: {reason}")


def takes_from(one, other):
    """Whether `one` replaces a text that `other` changes or stands next to. Whole lines also need the line break
    before them, so a text that ends with it may not be replaced either."""
    if one.start == one.end:
        return False
    return (one.start < other.anchor_start + len(other.anchor) and other.anchor_start < one.end
            or one.start < other.start < one.end + other.whole_lines)


PHP_TOKEN_RE = re.compile(r"""//[^\n]*|/\*.*?\*/|'(?:\\.|[^'\\])*'|"(?:\\.|[^"\\])*"|=>|"""
                          r"""(?:[\w\\]|\{\{\w+\}\})+(?:::\w+)?|\S""", re.S)


def array_keys(text):
    """The keys of the array entries in a piece of PHP, without the keys of arrays inside them."""
    keys, entry, depth = set(), [], 0
    for token in PHP_TOKEN_RE.findall(text):
        if token.startswith(("//", "/*")):
            continue
        if token in (")", "]", "}"):
            depth -= 1
        if depth == 0:
            if token == "=>" and len(entry) == 1:
                keys.add(entry[0].strip("'\""))
            entry = [] if token == "," else [*entry, token]
        if token in ("(", "[", "{"):
            depth += 1
    return keys


def stay_a_list(one, other):
    """Whether two texts that are put next to each other are entries of one list: `, a` and `, b`, or `a, ` and `b, `."""
    one, other = one.strip(), other.strip()
    return one.startswith(",") and other.startswith(",") or one.endswith(",") and other.endswith(",")


def refuse_conflicts(path, edits):
    for one, other in itertools.combinations(edits, 2):
        for replaced, touched in ((one, other), (other, one)):
            if takes_from(replaced, touched):
                raise conflict(path, replaced.feature, touched.feature,
                               f"one replaces {replaced.anchor!r}, the other changes the text at {touched.anchor!r}")
        if not one.start == one.end == other.start == other.end:
            continue
        if path.endswith(".php"):
            for key in sorted(array_keys(one.text) & array_keys(other.text)):
                raise conflict(path, one.feature, other.feature, f"both add the array key {key!r}")
        if not one.whole_lines and not other.whole_lines and not stay_a_list(one.text, other.text):
            raise conflict(path, one.feature, other.feature,
                           f"{one.text!r} and {other.text!r} go into the line at one point and are not entries of a list")


ENV_NAME_RE = re.compile(r"^[ \t]*(?:export[ \t]+)?([A-Za-z_][\w.]*)[ \t]*=", re.M)


def refuse_repeated_variables(path, pieces):
    text = "".join(piece for _, piece in pieces)
    owners = [owner for owner, piece in pieces for _ in piece]
    seen = {}
    for match in ENV_NAME_RE.finditer(text):
        owner = next(filter(None, owners[match.start(1):match.end()]), "template/")
        name = match.group(1)
        if name in seen:
            raise conflict(path, seen[name], owner, f"the variable {name!r} would be there twice")
        seen[name] = owner


RAW_USE_LINE_RE = re.compile(r"^use [^;]+;$")


def drop_repeated_imports(text):
    """PHP stops on a second `use` line for one name."""
    lines, seen = [], set()
    for line in text.split("\n"):
        if not RAW_USE_LINE_RE.match(line) or line not in seen:
            lines.append(line)
        seen.add(line)
    return "\n".join(lines)


def apply_edits(path, text, edits):
    """The text with all edits in it. Each edit was found in the same text, so no edit depends on another one."""
    refuse_conflicts(path, edits)
    pieces, position = [], 0
    # At one point whole lines go first, so that they do not split the line that another edit adds to.
    for edit in sorted(edits, key=lambda e: (e.start, e.end, not e.whole_lines)):
        pieces += [(None, text[position:edit.start]), (edit.feature, edit.text)]
        position = edit.end
    pieces.append((None, text[position:]))
    if os.path.basename(path).startswith(".env"):
        refuse_repeated_variables(path, pieces)
    merged = "".join(piece for _, piece in pieces)
    return drop_repeated_imports(merged) if path.endswith(".php") else merged


def merge_changes(features, kit_name):
    """The new text of every file of template/ that the features change, before the tokens are filled."""
    shared_files = set(copied_paths(TEMPLATE)[0])
    texts, edits = {}, {}
    for feature in features:
        where = f"{kit_name}/{feature.name}/changes.json"
        for path, changes in feature.changes.items():
            texts[path] = read_shared_file(path, shared_files, where)
            edits.setdefault(path, []).extend(
                find_edit(change, feature.name, texts[path], f"{where}: {path}") for change in changes)
    return {path: apply_edits(path, texts[path], edits[path]) for path in texts}


def refuse_feature_modules(modules, features):
    # Ignores case, because Notes and NOTES are one folder on a Mac.
    for module in modules:
        for feature in features:
            if module.lower() in (m.lower() for m in feature.modules):
                raise InputError(f"module name {module!r} is already used by the feature {feature.name!r}")


def validate(args, kit, allow_hidden):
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
    features, added = parse_features(args.features, kit, allow_hidden)
    refuse_feature_modules(modules, features)
    refuse_taken_paths(features)
    return namespace, modules, features, added, merge_changes(features, os.path.basename(kit))


def main(argv=None, kit=KIT, allow_hidden=False):
    """`allow_hidden` is for the tests of this repository. The command has no way to set it."""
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
        namespace, modules, features, added, changed = validate(args, kit, allow_hidden)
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
    copy_tree(TEMPLATE, target, tokens, changed)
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
