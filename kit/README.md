# The kit

Optional features for a new product. `scripts/new-repo.py --features <names>` copies them into the product that it creates. The kit has no feature yet.

## Layout of a feature

```
kit/<feature>/feature.json
kit/<feature>/files/...
```

Every folder in `kit/` is a feature, and the folder name is the name that `--features` takes: lowercase letters, digits and hyphens, starting with a letter. `default` is not a feature name.

`feature.json` has two keys, and both are always present:

```json
{
    "needs": ["other-feature"],
    "default": true
}
```

- `needs`: the features that this one does not work without. The script adds them and prints which ones it added.
- `default`: whether the feature is part of `--features default`.

## Files

Everything in `files/` is copied over the product, at the same path. The files and their paths may carry the tokens of `template/`, such as `{{PRODUCT_NAMESPACE}}`. The README of this repository lists them.

A feature may have no module, one or several. They are not listed in `feature.json`: each folder in `files/{{PRODUCT_NAMESPACE}}/` is a module, and the script adds its name to `modules.php`. A module follows the rules of every product module: it has a `<Module>ServiceProvider.php`, and it may not import from another module, except in the cases that the section "Imports between modules" of the README allows. That also holds for a module of a feature that is listed in `needs`.

No feature may have a module named `Health`, in any mix of upper and lower case, because every product has that module already. Two features that have files in the same module spell its name the same way, including upper and lower case.

A feature may not carry a file that `template/` or another feature already has. Changing a file that every product has, such as `config/cors.php`, is not supported yet.

## Tests

For every feature in this folder, `tests/test_kit.py` checks the folder name, the two keys in `feature.json`, that the needed features exist, the module names, and that no file path is taken. It does not check the service provider or the imports of a module. Those are checked by the five checks of a product that is created with the feature.

The features in `tests/fixtures/kit/` are for the tests only, and no option of the script selects them. They have the same layout, so they also serve as an example.
