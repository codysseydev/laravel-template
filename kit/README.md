# The kit

Optional features for a new product. `scripts/new-repo.py --features <names>` copies them into the product that it creates. The kit has no feature yet.

## Layout of a feature

```
kit/<feature>/feature.json
kit/<feature>/files/...      new files
kit/<feature>/changes.json   changes to files that every product has, optional
```

Every folder in `kit/` is a feature, and the folder name is the name that `--features` takes: lowercase letters, digits and hyphens, starting with a letter. `default` is not a feature name.

`feature.json` has three keys, and all are always present:

```json
{
    "needs": ["other-feature"],
    "default": true,
    "hidden": false
}
```

- `needs`: the features that this one does not work without. The script adds them and prints which ones it added. Features may not need each other in a circle.
- `default`: whether the feature is part of `--features default`.
- `hidden`: `true` until the last pull request of the feature is merged. Nobody can choose a hidden feature with the command, directly or through a feature that needs it, and it is never part of the default set, also with `"default": true`. The tests of this repository can choose it, because they call `main()` in `scripts/new-repo.py` with `allow_hidden=True`. The command has no option for that.

## Files

Everything in `files/` is copied over the product, at the same path. The files and their paths may carry the tokens of `template/`, such as `{{PRODUCT_NAMESPACE}}`. The README of this repository lists them.

A feature may have no module, one or several. They are not listed in `feature.json`: each folder in `files/{{PRODUCT_NAMESPACE}}/` is a module, and the script adds its name to `modules.php`. A module follows the rules of every product module: it has a `<Module>ServiceProvider.php`, and it may not import from another module, except in the cases that the section "Imports between modules" of the README allows. That also holds for a module of a feature that is listed in `needs`.

No feature may have a module named `Health`, in any mix of upper and lower case, because every product has that module already. Two features that have files in the same module spell its name the same way, including upper and lower case.

The script stops when `files/` has a path that `template/` or another selected feature has, in any mix of upper and lower case. To change a file that every product has, use `changes.json`.

## Changes to shared files

`changes.json` names files of `template/`, and for each one a list of edits:

```json
{
    "bootstrap/providers.php": [
        { "after": "use Framework\\Cors\\CorsServiceProvider;", "add": ["use Framework\\Ink\\InkServiceProvider;"] },
        { "after": "    CorsServiceProvider::class,", "add": ["    InkServiceProvider::class,"] }
    ],
    "bootstrap/app.php": [
        { "after": "'health.limit' => LimitStatusRequests::class", "add": ", 'stamps.label' => LabelStamps::class" }
    ]
}
```

| Edit | What it does |
|------|--------------|
| `{"after": "<text>", "add": ...}` | Adds something after the text. |
| `{"before": "<text>", "add": ...}` | Adds something before the text. |
| `{"replace": "<text>", "with": ...}` | Puts something in the place of the text. An empty `with` removes it. |

- The text to look for has to be in the file of `template/` exactly once. It is compared before the tokens are filled, so it has `{{PRODUCT_NAMESPACE}}` where the file has it. The added text may have tokens too.
- `add` as a string goes into the line, next to the text. `add` as a list is whole lines, which go below (`after`) or above (`before`) the line that has the text. `with` is a string or a list of lines. A list has no line break after its last line, so when the replaced text ends with a line break, end the last line with one too.
- The script sorts the `use` lines of a PHP file, so a new one can go below any other.
- `modules.php` cannot be changed, because the script writes it. `composer.json` and `composer.lock` cannot be changed either: packages for single features are not supported yet.

### Two features, one file

Every edit is looked up in the file as it is in `template/`, so the order of the features does not decide what an edit finds. Whole lines at the same point are all added, in the order of the features, also when two features add the same lines. They come before text that goes into a line.

A `use` line that two features add is there once.

The script stops, names the features, the file and the text, and creates nothing when:

- two edits replace the same text or parts of it,
- an edit stands at a text that another one replaces, or adds lines directly below a line break that another one replaces,
- two texts go into a line at the same point, unless both start with a comma or both end with one, as entries of a list do,
- a variable would be twice in `.env.example` or `.env.ci`,
- two features add the same array key at the same point of a PHP file. Only the outer keys of the added text count, so two entries may both have a key `driver` inside.

These rules also hold for two edits of one feature.

### What the script cannot see

- Whether Pint accepts the result. An entry for a list on one line has to go into that line. An empty list, such as `'exposed_headers' => []` in `config/cors.php`, is best changed with `replace`, and then a second feature that does the same is refused.
- An edit cannot look for text that another feature adds, also not for that of a feature in `needs`.
- A second call of a method that sets a value wins over the first one without a message. `$middleware->alias([...])` in `bootstrap/app.php` is one: a second call removes `health.limit`. Add to the list of the call that is there.
- The same array key at two different points of a file, or a key that the file already has. The same key added once as whole lines and once as text in the line is at two points.
- Two different classes with the same short name, imported into one file. PHP stops on them.

## Tests

For every feature in this folder, `tests/test_kit.py` checks the folder name, `feature.json` and `changes.json`, that no visible feature needs a hidden one, the module names, and that the files and changes of all features fit together. It does not check the service provider or the imports of a module. Those are checked by the five checks of a product that is created with the feature.

The features in `tests/fixtures/kit/` are for the tests only, and no option of the script selects them. They have the same layout, so they also serve as an example. `test-stamps` is hidden and changes the list of service providers, the middleware, a config file, `.env.example` and `phpunit.xml`.
