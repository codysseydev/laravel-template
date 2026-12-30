# Project Rules Index

Before planning or editing, find the row whose globs match the file's path and read that rule file. Each rule file is a copy of a Kanon reference with a `paths:` header added, kept in line with the Kanon source repository by this repository's own `scripts/sync-rules.py`. Edit a rule here only to record a decision the product made on purpose. An edited synced copy shows as drift and the next sync overwrites it, so put product decisions in a file named `local-<topic>.md` in this folder. The sync and the check never touch `local-` files.

The copies are pinned to one commit of the Kanon source repository. `scripts/rules-manifest.json` records that commit in `source.commit`, for each rule copy its source path, its globs and the sha256 of the source, and under `skills` the stack name and the sha256 of each skill file the sync writes to `.claude/skills/`.

- `python3 scripts/sync-rules.py --check` compares each rule copy and each file in the synced skill folders with the manifest and exits 1 on drift, a missing file or a file the manifest does not list. It needs no network and no git.
- `python3 scripts/sync-rules.py` restores the copies from the pinned commit. It fetches that commit, so it needs network unless `.cache/` already has it or you give a checkout of the Kanon source repository with `--skills <dir>` or the `KANON_SKILLS_DIR` environment variable.
- `python3 scripts/sync-rules.py --update` moves the pin and rewrites the copies and the manifest: to the newest main when it fetches, to the `HEAD` of the checkout when `--skills` or `KANON_SKILLS_DIR` is given. Add `--ref <sha>` (the full sha) to pick the commit, and pin only a commit that is on main of the Kanon source repository, because products fetch it from there. Review the diff and commit the manifest and the copies together. `--update` does not regenerate `kanon-phparkitect.php`, `kanon-phpstan.neon` and `kanon-phpstan-rules.php`, the compiled gate checks, so they stay at the commit the template pinned. A product that already exists does not get new checks from a newer template.

| Applies to | Rule file | Governs |
| --- | --- | --- |
| {{PRODUCT_NAMESPACE}}/**, Framework/** | .ai/rules/architecture.md | Modules as bounded contexts, vertical slices, placement, naming |
| {{PRODUCT_NAMESPACE}}/** | .ai/rules/authorization.md | Gates, ownership, guards, authorization from the authenticated principal |
| AdminPanel/** | .ai/rules/filament.md | Filament resources, pages and actions. Loads nowhere yet: the repo has no admin panel folder |
| routes/**, {{PRODUCT_NAMESPACE}}/**/*-routes.php, *Controller.php, *Request.php, *Resource.php | .ai/rules/http-api.md | Routes, middleware, form requests, API resources, webhooks |
| {{PRODUCT_NAMESPACE}}/**, Framework/** | .ai/rules/integrations.md | Third-party APIs, SDKs, outbound HTTP |
| {{PRODUCT_NAMESPACE}}/**, Framework/**, tests/Architecture/** | .ai/rules/isolation.md | What may cross a module boundary: contracts, published events, read-only queries by id, and another module's factories in tests |
| {{PRODUCT_NAMESPACE}}/**, Framework/** | .ai/rules/models-domain.md | Models, enums, DTOs, events, exceptions, naming |
| {{PRODUCT_NAMESPACE}}/**, Framework/** | .ai/rules/orchestration-di.md | Orchestrator pattern, handlers, jobs, listeners, dependency injection |
| {{PRODUCT_NAMESPACE}}/**, Framework/** | .ai/rules/performance.md | Eloquent and query-builder queries, list and report endpoints, eager loading, `$with` |
| database/**, config/**, bootstrap/providers.php, service providers, migrations, factories | .ai/rules/persistence.md | Migrations, factories, config, service providers, schedules |
| {{PRODUCT_NAMESPACE}}/**, Framework/**, tools/** | .ai/rules/php-core.md | Every production PHP class, whatever the framework |
| {{PRODUCT_NAMESPACE}}/** | .ai/rules/reliability.md | Batch imports, bulk jobs and other code that processes many independent records |
| **/Tests/**, tests/**, database/** | .ai/rules/testing.md | Test shape, coverage, factories in tests |
