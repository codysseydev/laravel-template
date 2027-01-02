# Factory project file: laravel-template

Holds laravel-template's specifics for the factory playbook in codysseydev/codyssey-skills (playbooks/factory.md). `factory-onboard` wrote the first version from the repo. A PR that changes a check command or the local setup updates this file in the same change.

## Checks

The gates are the checks in `.factory/recipe.yml`: `unit` (`tests.test_new_repo`, `tests.test_kit`, `tests.test_sort_imports`), `drift` (`tests.test_rules_drift`, `tests.test_kanon_compiled`) and `gates` (`tests.test_gates`, the Docker gate run with `LARAVEL_TEMPLATE_GATES=1`). Together they run every test file in `tests/`. A new test file has to be added to one of them, because each check names its files. The recipe has no other gates.

A skipped test also exits 0, so read the output: no check should report skipped tests. Without `LARAVEL_TEMPLATE_GATES=1` the Docker tests in `tests.test_gates` are skipped.

## Review

Review the diff of `template/`, `module-template/`, `kit/`, `scripts/new-repo.py`, `scripts/compile-kanon-checks.py` and `tests/`. `tests/fixtures/kit/` holds features for the tests only, and a normal user must not be able to choose them. `kit/README.md` has the rules for a feature. A generated repository must stay green on its own five gates, so a change to `template/`, `module-template/`, `kit/` or `tests/fixtures/kit/` is confirmed by the `gates` check, not by `unit` and `drift` alone. `template/.factory/recipe.yml` is the recipe every generated product gets. It is not the recipe of this repository.

These files are copies or generated, and are never edited by hand:

- `template/.ai/rules/` (except `index.md`): copies of the Kanon references in codysseydev/codyssey-skills at the commit pinned in `template/scripts/rules-manifest.json`.
- The Kanon skill folders in `template/.claude/skills/` (`laravel-kanon`, `kanon-pr-audit`, `core-kanon`, `php-kanon`, listed under `skills.files` in the manifest): copies from the same pin. The other folders there belong to the template and are edited here.
- `template/kanon-phparkitect.php`, `template/kanon-phpstan.neon` and `template/kanon-phpstan-rules.php`: written by `python3 scripts/compile-kanon-checks.py` from the same pin. The rule list is in that script.

The `drift` check fails when a copy differs from the manifest or from its source at the pin, and when a generated file is not current. A rule change goes upstream first and comes back by moving the pin:

1. `python3 template/scripts/sync-rules.py --update` rewrites the copies and the manifest. Pin only a commit that is on `main` of codyssey-skills and where `node kanon/kanon-compile/scripts/compile.mjs prove` passes in a checkout of it.
2. `python3 scripts/compile-kanon-checks.py` rewrites the three generated files.
3. `python3 -m unittest tests.test_kanon_compiled` confirms them. Commit the regenerated files with the new manifest.

The README lists wrong code that the import check lets through ("What the check cannot see") and what six of the compiled checks miss ("Compiled Kanon checks"). Look for those by eye.

## Scaffolding

`python3 scripts/new-repo.py --name <name> --slug <slug> --pitch <line> --target <dir> [--features a,b] [--modules A,B]` builds a product repository from `template/`, `kit/` and `module-template/`. Use it to try a template change by hand, with a target outside this repository. The kit has no feature yet, so `--features` is refused today. After a change to `template/composer.json`, run `composer update` in a generated repository and copy its `composer.lock` back to `template/`. Work in the checkout directly; there is no implementer agent.

## Local setup

No dependency install. What each check needs:

- `unit`: `python3` and git. One test also needs Node and is skipped when `node` is not on the PATH.
- `drift`: git and Node 22.18 or a later 22.x, or Node 24.2 or newer. It reads the pinned codyssey-skills commit from `KANON_SKILLS_DIR` when that is set, otherwise it fetches the commit once into `template/.cache/codyssey-skills` (gitignored), so a fresh clone needs the network. `tests.test_kanon_compiled` fails, it does not skip, when Node or the commit is missing. `tests.test_rules_drift` skips its comparison with the source only when the source repository cannot be reached, and fails when `KANON_SKILLS_DIR` names a checkout without the commit.
- `gates`: Docker with Compose, and the network for the images and the Composer packages.

## Cleanup

From the recipe's `teardown` section, in order, from the repo root.

1. `docker`: `for p in laravel-aardvark-works laravel-zebra-desk laravel-session-pack-tracker laravel-route-list-default laravel-route-list-custom laravel-breach laravel-kit-notes laravel-kit-tags; do docker compose -p $p-factory down -v --remove-orphans >/dev/null 2>&1; done; true`

The tests remove their own containers, networks and volumes when they end. This step covers a run that was stopped halfway. It always exits 0, so confirm with `docker ps -a` that nothing is left. The built images (`<slug>-factory-php`) stay and make the next run faster.

## Notes

The `gates` check takes three to five minutes when Docker already has the base images and the build cache, depending on how busy the machine is (193 and 277 seconds measured on 2027-01-02). The first run on a machine takes longer because it pulls and builds the images. It generates eight repositories, one after the other, and each is a Compose project: `laravel-aardvark-works-factory`, `laravel-zebra-desk-factory`, `laravel-session-pack-tracker-factory`, `laravel-route-list-default-factory`, `laravel-route-list-custom-factory`, `laravel-breach-factory`, `laravel-kit-notes-factory` and `laravel-kit-tags-factory`. No host ports are published.

The project names are fixed, so two gate runs of this repository must not overlap on one Docker daemon: the teardown of one removes the containers of the other. The `laravel-` prefix keeps them apart from the gate run of codysseydev/symfony-template, which uses similar product names. When a test adds or renames a slug, change the `teardown` in `.factory/recipe.yml` with it.

The README holds the flag and token reference.

## Post-merge

After the PR merges, the archive run reads the deploy check on the merge commit and looks for new Sentry issues. Name the check run and the Sentry project here, or leave `none`. The deploy check is never a GitHub Actions job, so a check run from GitHub Actions counts as not exercised.

- Deploy check: none
- Sentry: none
