# Laravel template

Template repository for the software factory. `scripts/new-repo.py` copies `template/` into a new product repository: PHP 8.6, Laravel 13, modules as root namespaces (no `app/` folder), one sample slice, and five gates that run in Docker.

## Prerequisites

- `python3` runs `scripts/new-repo.py` and, in every product, `scripts/sync-rules.py`.
- Node 20 or newer runs `.claude/skills/kanon-pr-audit/scripts/findings.mjs`, which `/preflight` calls. The skill folders hold no Python scripts.
- Docker runs the gates, not the tests in this repository.

A skill of the same name in `~/.claude/skills/` wins over the project copy in `.claude/skills/` (Claude Code: "Enterprise over personal, and personal over project"). A developer who has an older personal `laravel-kanon` or `kanon-pr-audit` runs that one, not the product's pinned copy. Remove or update the personal copy to use the pinned one.

## Make a repository

```
python3 scripts/new-repo.py --name "Sample Product" --slug sample-product \
    --pitch "One line." --target ../sample-product --modules Orders,Billing
```

The target must be missing or empty. The script fills the tokens, refuses to finish if any `{{TOKEN}}` is left, runs `git init` and makes the first commit. Exit code 2 means bad input.

| Flag | Meaning |
|------|---------|
| `--name` | Product name. No double quote, backslash or dollar sign. |
| `--slug` | Lowercase letters, digits and hyphens. Names the Compose project `<slug>-factory`. |
| `--pitch` | One line. |
| `--target` | Directory to create. |
| `--namespace` | PHP namespace and folder for the product modules. Default: StudlyCase of `--name`. |
| `--features` | Comma-separated names of kit features, or `default`. Refused today, because the kit has no feature yet. See [The kit](#the-kit). |
| `--modules` | Comma-separated StudlyCase names. Each gets an empty module: a service provider, a route file, a `Migrations/` folder and one passing test. |
| `--date` | `YYYY-MM-DD`, default today. |
| `--no-git` | Skip `git init` and the first commit. |

## Tokens

| Token | Filled with |
|-------|-------------|
| `{{PRODUCT_NAME}}` | `--name` |
| `{{PRODUCT_SLUG}}` | `--slug` |
| `{{PRODUCT_PITCH}}` | `--pitch` |
| `{{PRODUCT_NAMESPACE}}` | `--namespace` |
| `{{DATE}}` | `--date` |

Folder and file names may carry tokens. `module-template/` is the stub for one `--modules` entry and uses `{{MODULE}}` and `{{MODULE_LOWER}}`.

## The kit

The kit is a set of optional features for a new product, as an API without screens. Each feature is a folder in `kit/`, and `--features` copies the chosen ones into the product. A feature can also change files that every product has, such as `bootstrap/app.php`. [kit/README.md](kit/README.md) describes how to write one.

No feature can be chosen yet. The kit is empty, so every use of `--features` is refused today, `default` included.

- `--features a,b` adds `a`, `b` and every feature that they need. The script prints all selected features, and for each one that it added, the feature that needs it.
- `--features default` adds all features of the default set. Other names can follow, as in `--features default,a`.
- Without `--features` the product gets no kit feature.
- An empty list, an unknown name and a name that is listed twice are refused.
- A hidden feature is one that is not finished. It is refused, and so is a feature that needs it. It is not part of the default set.
- Selected features that do not fit together are refused, for example when both replace the same line of a shared file.
- A name in `--modules` is refused when a selected feature has a module of that name, in any mix of upper and lower case. Without that feature the name is accepted.

The script refuses these before it creates anything: it ends with exit code 2, and there is no folder.

## What the generated repository has

- `modules.php`: the one list of modules. Provider registration, the app path in `bootstrap/app.php`, PHPArkitect, PHPStan, Rector and the module isolation rule read it. PHPUnit scans the namespace folder and `ModuleListTest` fails when the folder and the list disagree.
- Eloquent strict mode is on in every environment. In production a lazy load is logged as a warning and does not throw; a missing or discarded attribute still throws. Eloquent flags a lazy load only on models from a query that returned several rows, or from `cursor()`.
- Module isolation: a module may import from another one only to implement its interface, to listen to its published event, or in a test. See [Imports between modules](#imports-between-modules).
- `tests/Feature/`: the suite for tests that run two modules together, with one placeholder test.
- `Health/GetStatus`: the sample slice. A query, its handler wired with `Bus::map`, a `DatabaseConnectionProbe` that asks whether the database answers, a controller, a resource, a rate limit middleware and feature tests that need MySQL. `GET /api/health/status` needs no sign-in and answers `app` and `database_reachable` under `data`, without the environment. When the database does not answer, the response stays 200 with `database_reachable: false`. One network address gets 60 requests a minute, then 429 with the seconds to wait in the message. There is no limit while the cache does not answer. Behind a proxy that the product does not trust, all callers share one address and one limit (Laravel Cloud's proxy is trusted by itself).
- `.factory/recipe.yml`: setup, checks and teardown. Checks run in Docker with a dedicated Compose file (php, mysql and redis) and project name, publish no host ports and do not touch a running dev stack.
- Gates: `pint --test`, `phparkitect check`, `phpstan` at level max, `rector --dry-run`, `php artisan test`. `composer gates` runs all five. PHPArkitect also runs ARCH-014, INT-008 and MD-010, and PHPStan also runs AUTH-004, AUTH-005, AUTH-006, HTTP-004, HTTP-009, HTTP-015, HTTP-018, MD-001, MD-002, MD-004, MD-008, MD-012, MD-017, MD-022, MD-032, PERF-003, PERS-009 and PHP-002, from the generated `kanon-phparkitect.php`, `kanon-phpstan.neon` and `kanon-phpstan-rules.php` (see "Compiled Kanon checks").
- A passing test run does not prove that the code is free of deprecations. `phpunit.xml` fails on deprecations, notices and warnings, but Laravel drops deprecations in tests once the application has started. In such a test, `$this->withoutDeprecationHandling()` turns a deprecation into an exception.
- Dev stack: `docker-compose.yml` plus `docker-compose.dev.yml` (Traefik, PHP, MySQL 8.4, Redis, Mailpit, queue, scheduler), started with `spin up`. See [Local development with a frontend](#local-development-with-a-frontend).
- CORS: `config/cors.php` allows the one origin in `FRONTEND_URL` with credentials, so a browser frontend can call `/api`. A bad value stops the app at boot; an empty one allows nothing.
- PHP: the images and the workflows run PHP 8.6, and `composer.json` allows `^8.5`. That range does not prove that the code runs on 8.5. PHPStan reads it, but reports only new syntax. New functions and classes, such as `stream_last_errors()` and `new \Uri\Rfc3986\UriBuilder()`, pass every gate on 8.6 and stop on 8.5. `composer update` on the 8.6 image can also lock packages that need 8.6.
- A product that really runs on 8.5 has to check it there: set both `FROM` lines in `Dockerfile` and the `php-version` of the five workflows to 8.5, run `composer config platform.php 8.5.0` and then `composer update`, so that Composer locks only packages that install on 8.5, and run the gates and the tests on that image. A class that 8.5 does not have shows up only when a test runs the line that uses it.
- Before a product goes live on the image: the 8.6 images of `serversideup/php` v5.2.9 carry phpredis 6.3.0RC1, a release candidate. It is accepted for development and CI. Raise the image tag to one with a stable phpredis first (`php --ri redis` shows the version).
- GitHub Actions for the five gates.
- The Kanon skills `laravel-kanon`, `kanon-pr-audit`, `core-kanon` and `php-kanon` in `.claude/skills/`, synced from one pinned commit, and `.ai/kanon.yml` (`mode: canon-first`), which `kanon-pr-audit` reads. `standards-discovery` is not shipped.

## Imports between modules

PHPArkitect bans an import from one module into another (`composer arkitect`, rule `ModuleIsolationRules`). It scans production classes and the tests inside the modules. A few imports are allowed because of what the importing class does. There is no list of exceptions to edit: write the class in one of the shapes below and its imports pass.

In the examples, `Billing` owns the interface and publishes the event, and `Orders` is the module that imports.

### What is allowed

**A class that implements the interface of another module** may import that interface, the types in its method signatures (native types, `@param` and `@return`) and the exceptions in its `@throws` tags.

```php
namespace Shop\Billing\Invoice;

interface ReadsOrderTotal
{
    /** @throws OrderMissingException */
    public function totalOf(int $orderId): OrderTotal;
}
```

```php
namespace Shop\Orders\Order;

final readonly class OrderTotalReader implements ReadsOrderTotal
{
    public function totalOf(int $orderId): OrderTotal { /* ... */ }
}
```

**The service provider that binds that class** may import the interface, and nothing else from the other module.

```php
$this->app->bind(ReadsOrderTotal::class, OrderTotalReader::class);
```

The check accepts `bind`, `bindIf`, `singleton`, `singletonIf`, `scoped`, `scopedIf`, `instance` and the `$bindings` and `$singletons` properties, on the container or on a facade. The call has to name the interface and a class of the provider's own module that implements it.

**A listener** may import a published event of another module. An event is published when its class implements `Framework\Events\PublishedEvent`. A class is a listener when a public `handle()` or `__invoke()` takes the event as its first parameter.

```php
namespace Shop\Billing\PayInvoice;

final readonly class InvoicePaidEvent implements PublishedEvent
{
    public function __construct(public int $invoiceId, public int $orderId) {}
}
```

```php
namespace Shop\Orders\Order;

final readonly class MarkOrderPaid
{
    public function handle(InvoicePaidEvent $event): void { /* ... */ }
}
```

**The service provider that registers that listener** may import the event.

```php
$events->listen(InvoicePaidEvent::class, MarkOrderPaid::class);
```

**A test that needs rows of another module** may import that module's factories and the models they make. Name the factory. The check reads the model from `#[UseModel]`, then from `$model`, never from a docblock or a return type.

```php
$invoice = InvoiceFactory::new()->create();   // allowed, and the test may now name Invoice
$invoice = Invoice::factory()->create();      // banned, the factory is not named
```

**A test of a listener** may create the published event, when a production class of the same module handles it.

```php
new MarkOrderPaid()->handle(new InvoicePaidEvent(1, 7));
```

**A test may import what the production classes of its own module may import from an interface they implement**: the interface, the types in its method signatures and its `@throws` exceptions. The test may call the implementing class, mock or stub the interface, or fake it.

```php
$this->expectException(OrderMissingException::class);
new OrderTotalReader()->totalOf(0);
```

```php
$orders = $this->createStub(ReadsOrderTotal::class);
$orders->method('totalOf')->willReturn(new OrderTotal(1));
```

A class counts as a test when it is in a `Tests` folder of the module or extends PHPUnit's `TestCase`.

### What stays banned

- Everything else in another module: commands, queries, handlers, value objects outside a signature, and events without the marker.
- Models and enums of another module, also when the interface names them in a signature, in a test, and when they carry the marker. The one exception is the model of a factory that a test names. Put ids and scalars in the interface instead.
- Using the interface of another module without implementing it, also in a mock or a fake. The module that needs the answer owns the interface (ISO-003).
- A test that uses two modules in any other way. It belongs in `tests/Feature/`, which this check does not scan.

### What the check cannot see

Some correct code is reported. Write it another way:

| Reported | Write instead |
|---|---|
| A binding or registration in a loop | One call per interface or event |
| `when()->needs()->give()` | `bind()` |
| `$this->app?->bind()` | `$this->app->bind()` |
| Named arguments in another order: `bind(concrete: ..., abstract: ...)` | The interface or event first |
| A provider that is itself the listener or the implementing class and names itself through `self::class` or `static::class` | A listener or an implementing class of its own |
| A provider that implements the interface and imports a type from its signature | An implementing class of its own |
| A binding in a trait that the provider uses | The binding in the provider |
| A binding closure that calls your own maker class | A closure or class name that names the implementing class |
| An anonymous class as the production implementation | A class with a name |
| The model of a factory that overrides `modelName()` or names the model only in its docblock | `#[UseModel]` or `$model` on that factory |
| A closure as listener, an event subscriber, or a listener method with another name | A listener class with `handle()` or `__invoke()` |

Some wrong code passes, so a review has to look for it:

- A class with the shape of a listener that no provider registers.
- A listener, or the provider that registers it, that creates the other module's event itself (`new InvoicePaidEvent(...)`). Only the module that owns the event may create it in production code (ISO-002).
- A test that names a sibling factory and uses the sibling model for more than seeding rows, such as `Invoice::query()->first()`. ISO-018 allows the import only to seed the rows its own module reads.
- A call named `bind()` or `listen()` on an object that is not the container or the dispatcher.
- A static property of another module's class (`Invoice::$name`) and a class in an inline `/** @var Invoice $x */`. PHPArkitect does not record these names.
- A class in `@param` or `@return` when the native type is not exactly `array`. PHPArkitect sees `Invoice` in `@param list<Invoice> $x` on `array $x`. It does not see it on `?array`, `iterable`, `object` or `Collection` (`Collection<int, Invoice>`), or when the native type is missing.
- A class name in a string. Rector turns the name of an existing class into `::class`, and then the check sees it.

A class outside a `Tests` folder that PHP cannot load has no role, so its imports are reported. A class in a `Tests` folder is a test by its folder and keeps the imports that a test may have.

Some mistakes outside a `Tests` folder stop the whole run instead, and then PHPArkitect reports no imports at all. Fix the mistake and run it again. Examples:

- A production class whose parent, interface or trait does not exist. The message names the missing one.
- A class that misses a method of its interface, declares it with a wrong signature, or extends a final class.
- A readonly class that extends a class that is not readonly.
- A class declared twice.
- Some syntax errors in a production file, such as a missing semicolon. The message may not name the file. `php -l` on the files you changed finds it. A missing closing brace does not stop the run, and the message names the file.

### Add a shared kernel

A shared kernel is a module that every other module may import from without a role. Name it in `SHARED_KERNELS` in `tests/Architecture/ModuleIsolationRules.php`:

```php
private const array SHARED_KERNELS = ['Money'];
```

The kernel itself still may not import from the other modules. ISO-004 allows no shared kernel for domain concepts, so record the decision in `docs/decisions/`. Shared infrastructure goes in `Framework/`, which every module may use.

## Local development with a frontend

- Run the frontend on `http://localhost:3000` and the API on `http://localhost:8000`. Both sit on the site `localhost` (cookies ignore the port), so `SameSite=Lax` cookies are sent and a host-only `XSRF-TOKEN` cookie is readable by the frontend's JavaScript. The template sets no session or CSRF cookie today and does not ship Sanctum; this pairing is what cookie auth needs once a product adds it.
- `config/cors.php` allows one origin with credentials: `FRONTEND_URL`, `http://localhost:3000` in `.env.example`. Set it to the frontend's exact origin: one `http(s)://host[:port]`, no path, no trailing slash, no list, never `*`. A value that is not one origin stops the app at boot, in `Framework\Cors\CorsServiceProvider`, with an error that names `FRONTEND_URL`: the response is a 500 (the message shows with `APP_DEBUG=true` and is in `storage/logs/laravel.log`), and `artisan` commands stop too, so fix the value first. When it is empty or unset, no cross-origin caller is allowed and nothing fails.
- Open the browser at `localhost`, not `127.0.0.1`. `127.0.0.1` is another origin and does not match `FRONTEND_URL`.
- Traefik sends `<slug>.test` and `localhost` to the app. The router and service are named `laravel-<slug>`, and the Traefik in the dev stack reads only containers labelled `product.slug=<slug>` (`providers.docker.constraints` in `.infrastructure/conf/traefik/dev/traefik.yml`).
- A second product, or any Traefik without such a constraint, on the same Docker daemon registers this product's router as well. Slug-unique names avoid a name clash, but the ``Host(`localhost`)`` rule is still claimed by whichever unconstrained Traefik sees it. Host port 8000 is published by one stack at a time, so stop the other stack first.

## Test the template

```
python3 -m unittest discover -s tests
```

These tests build sample repositories and inspect them, and test the import sorter. They do not need Docker.

They need Node 22.18 or a later 22.x, or Node 24.2 or newer. `tests.test_kanon_compiled` compiles the three Kanon check files from the pinned commit. When `KANON_SKILLS_DIR` is unset, the run fetches that commit once, shallow, into `template/.cache/codyssey-skills` (gitignored) and needs the network for that first run. When it is set, it must name a checkout that has the commit, and then nothing is fetched. If the commit is missing there, the source comparison in `tests/test_rules_drift.py` fails, and `tests.test_kanon_compiled` falls back to that cache, fetching the commit when the cache lacks it. The Node 20 in Prerequisites is for products, not for these tests.

The gate run builds eight repositories. On three of them (namespaces that sort before and after Illuminate, Framework and Tests) it runs the whole recipe and asserts that Composer does not report the lock file as out of date. On two more, one with the default namespace and one with a custom one, it asserts that `route:list` and `make:class` find the application namespace, that Blade components and markdown mail render, and, in the one that has a `Listeners` module, that event discovery registers no listener. The sixth has a breaking class per compiled Kanon rule, and the run asserts that PHPArkitect and PHPStan report each rule. It also has correct classes that come close to a rule, and the run asserts that no Kanon check reports them. One of its modules imports from another, in production code and in tests, and the run asserts that PHPArkitect reports only the banned imports. The last two are made with the test-only features in `tests/fixtures/kit/`, which no option of the script selects. On both it runs the whole recipe, checks the lock file in the same way and then asks the application for the addresses of the features. In one product a chosen feature brings in the one it needs, two features change the same shared files, one of them is hidden, and all addresses answer 200. In the other only the needed feature is chosen, and the address of the first one answers 404. It needs Docker:

```
LARAVEL_TEMPLATE_GATES=1 python3 -m unittest tests.test_gates -v
```

`new-repo.py` re-sorts the `use` block of every PHP file after filling tokens, matching Pint's `ordered_imports` (alpha, const then class then function), because a namespace token changes the sort order per product.

## Rule copies

The files in `template/.ai/rules/` (except `index.md`) are copies of the Kanon references in [codysseydev/codyssey-skills](https://github.com/codysseydev/codyssey-skills) under `kanon/`. Each copy is a `paths:` header plus the source body. The Kanon skills in `template/.claude/skills/` (`laravel-kanon`, `kanon-pr-audit`, `core-kanon`, `php-kanon`) are byte-identical copies of the skill folders, without `tests/` and `fixtures/` folders and `*.test.mjs` files.

`template/scripts/rules-manifest.json` is the one record:

- `source.commit` is the pinned `codyssey-skills` commit. Every copy comes from that commit, never from `main`.
- `rules` lists each rule copy with its source path, its globs and the sha256 of the source. The manifest keeps the `{{PRODUCT_NAMESPACE}}` token in its globs; `new-repo.py` fills it per product.
- `skills.stack` (`laravel`) is the only hand-written skill input. The sync resolves the skill list from `playbooks/scripts/stack-sets.json` at the pinned commit, and `skills.files` records the sha256 of every skill file.

```
python3 template/scripts/sync-rules.py                      # restore the copies from the pinned commit
python3 template/scripts/sync-rules.py --check              # offline: exit 1 and list every drifted, missing or extra file
python3 template/scripts/sync-rules.py --update             # move the pin (see below) and rewrite copies and manifest
python3 template/scripts/sync-rules.py --update --ref <sha> # move the pin to one commit
```

`--update` without `--ref` pins the newest `main` when it fetches, but the `HEAD` of the checkout when `--skills` or `KANON_SKILLS_DIR` is given. Pin only a commit that is on `codyssey-skills` `main`, because products fetch the pin from there, and only a commit where `node kanon/kanon-compile/scripts/compile.mjs prove` passes in a checkout of `codyssey-skills`.

To move the pin, run `--update` in a branch, regenerate the three compiled check files (see [Compiled Kanon checks](#compiled-kanon-checks)), review the diff of those files, `.ai/rules/`, `.claude/skills/` and the manifest, and open a pull request. `--update` also deletes a skill file that left the set, unless it was edited, in which case it keeps the file and reports it.

`--check` needs no network and no git: it compares every copy with the manifest, and reports a missing, changed or extra file inside the managed skill folders. A folder in `.claude/skills/` that the manifest does not name is the product's own and is never touched. With `--skills <dir>` or `KANON_SKILLS_DIR` pointing at a git checkout that has the pinned commit, `--check` also compares each copy with its source at the pin and the manifest with the stack set. With either set to a folder that does not have the pinned commit, `--check` fails instead of checking offline.

There is one script. It finds its repository root as its own `scripts/..`, so it works on `template/` here and on the product root in a generated repository. Every product carries `scripts/sync-rules.py` and `scripts/rules-manifest.json` and runs `python3 scripts/sync-rules.py [--check]` from its root. Restoring or updating needs the pinned commit: a shallow fetch into `.cache/codyssey-skills` (gitignored; `new-repo.py` never copies a `.cache` folder into a product), or a checkout given with `--skills`. `tests/test_rules_drift.py` runs `--check` against the manifest, offline, and compares every copy with the source at the pinned commit. It reads the commit from `KANON_SKILLS_DIR`, or without it from the same shallow fetch. That comparison fails when the commit is missing and skips only when the source repository cannot be reached. Adding a rule means adding a manifest entry, running `--update --ref <the pinned sha>` (so the pin does not move) and adding a row to `template/.ai/rules/index.md`.

`.ai/kanon.yml` belongs to the product and the sync does not manage it. A product records its own rule decisions in `.ai/rules/local-*.md`. The check does not report those files as stray and the sync never modifies or deletes them. An edited synced copy shows as drift.

## Compiled Kanon checks

`template/kanon-phparkitect.php` (ARCH-014, INT-008, MD-010) and `template/kanon-phpstan.neon` (AUTH-004, AUTH-005, AUTH-006, HTTP-004, HTTP-009, HTTP-015, HTTP-018, MD-001, MD-002, MD-004, MD-008, MD-012, MD-017, MD-022, MD-032, PERF-003, PERS-009 and PHP-002) are the output of `kanon-compile` at the pinned commit. `phparkitect.php` requires the first, `phpstan.neon` includes the second after `spaze/phpstan-disallowed-calls`. Never edit them by hand. `kanon-phpstan-rules.php` is generated next to the neon (the PHPStan rule classes that the neon includes and registers). `template/pint.json` excludes `kanon-phparkitect.php` and `kanon-phpstan-rules.php` from Pint, which would rewrite them. MD-022 reads the parameter `event_class_names`, set to `*Event` in `PARAMS` of `scripts/compile-kanon-checks.py`, the suffix `ClassShapeRules` uses for domain events. An event with another name, such as `OrderPlaced`, is not checked. `scripts/compile-kanon-checks.py` holds the rule list and the compile command:

```
python3 scripts/compile-kanon-checks.py          # rewrite the three files from the pinned commit
python3 scripts/compile-kanon-checks.py --check  # write nothing, exit 1 when a file is missing or differs
```

Exit codes: 0 when the three files are current or were written; 1 when a file differs, is missing or does not compile (an unknown rule ID, a rule with no verified check, or an error the compiler reports, such as a file it cannot read or write); 2 when the check could not run (no git, no Node, a wrong Node version, a pinned commit that cannot be obtained, a `--dir` that is not a folder, a compiler that ended without a result, or an unexpected error in the script). 2 wins over 1.

It needs Node 22.18 or a later 22.x, or Node 24.2 or newer, and runs the compiler from a `git archive` of the pin in a temp folder. The pinned commit comes from `KANON_SKILLS_DIR` when that checkout has it, otherwise from the same shallow fetch `sync-rules.py` uses (network needed). `tests/test_kanon_compiled.py` runs `--check` and fails, it does not skip, when Node or the commit is unavailable.

To move the pin: run `sync-rules.py --update`, then `python3 scripts/compile-kanon-checks.py`, then `python3 -m unittest tests.test_kanon_compiled`, and commit the regenerated files with the new manifest.

A generated product that moves its own pin with `scripts/sync-rules.py --update` does not regenerate these three files, because the product has no `compile-kanon-checks.py` and no Node requirement for it. To regenerate them there, set `source.commit` in `template/scripts/rules-manifest.json` of a checkout of this template to the product's pin, run `python3 scripts/compile-kanon-checks.py` in it and copy the three files over.

Verified Kanon checks for the Laravel stack that stay out, and why:

| Rule | Reason |
|---|---|
| ARCH-001, ARCH-006 | Name `App\` namespaces, which a product does not have. |
| ARCH-003, ARCH-012 | Need `read_only_namespaces`. The template has no read-only context. |
| ARCH-016 | Its verified check is a PHPUnit test, and `kanon-compile` writes only PHPArkitect, PHPStan, Deptrac and Oxlint checks. The template carries that test by hand as `template/tests/Architecture/SliceCompletenessTest.php`, so every product runs it with `php artisan test`. |
| FIL-012 | The template does not install Filament, so no breaking widget can be shown in a generated project. The rule allows polling that is justified; the check reports such a widget unless it defines its own `getPollingInterval()`. |
| FIL-013 | Needs `panel_enum_namespaces`. The template has no Filament panel. |
| MD-021 | Bans class names ending in `Event`. `ClassShapeRules` recognises domain events by that suffix. |
| MD-023 | Reports an Eloquent model named `*Event` for `casts()`, which MD-001 demands, and `broadcastAs()` and `broadcastWith()` on broadcast events. It can come back when the check has those exemptions. |
| PERS-001 | Reports a `down()` whose comment gives the reason in words that look like code, such as `// return is not possible, the notes are gone` or `// drop() of the notes table cannot be undone.` It can come back when the check reads such a line as text. Then add `database/migrations/` to `$paths` in `template/phpstan.modules.php`: PHPStan scans only the migrations inside the modules today. |
| PERS-006 | Needs `read_model_factory_namespaces`, the product's own list of read-model factories that may be non-final. |
| TEST-001, TEST-010 | Target test classes, which PHPArkitect and PHPStan exclude. |
| INT-011, PERS-007 | Larastan already reports `env()` outside `config/` (`larastan.noEnvCallsOutsideOfConfig`). |
| INT-010 | Matches only a class that extends `Saloon\Http\Request`. The template does not require Saloon, and PHPArkitect stops on a class whose parent does not exist, so no breaking class can be planted without installing the package. |
| AUTH-007, INT-001, ISO-001, ISO-005, ISO-009, ISO-011 | Checked by Deptrac, which the template does not have. `ModuleIsolationRules` checks the imports between modules in PHPArkitect (see [Imports between modules](#imports-between-modules)). |
| MD-033 | A PHPStan level requirement. The template runs `level: max`. |
| PHP-012, PHP-016, PHP-018, PHP-022, PHP-030 | Catalog status `candidate`, so `kanon-compile` does not write them. ARCH-014, MD-012, MD-033, MD-017 and MD-032 are their Laravel counterparts. |

A check covers less than the text of its rule. Not found by these six, so a review still has to look for it:

- **AUTH-006:** a string literal in `can()` of a Form Request, in `#[Middleware]`, in `HasMiddleware::middleware()`, in `Route::group(['middleware' => ...])` or in `middlewareFor()`.
- **HTTP-015:** input that goes through a variable or a function first (`$data = $request->validated()`, `array_merge()`, `+`), `$request->validate()`, `safe()->all()`, and an array taken out of the input by a key.
- **MD-004:** a relation method that is not public, or that returns a relation in one branch only. A method with a wrong native return type, such as `mixed`, is not reported either.
- **MD-008:** `fill()->save()`, `forceFill()->save()`, `update()`, `save()` in a private helper, and an observer class whose name does not end in `Observer`.
- **MD-010:** a static call that builds a query (`Post::where()`, `Post::with()`, `Post::all()`, `Post::first()`, a static scope), any query or statement through an injected `ConnectionInterface` that the rule bans, raw SQL included, the global alias `\DB`, a file without a class, such as a route file, and an anonymous class, such as a migration. The check reports every named production class that uses `Illuminate\Support\Facades\DB`, `DB::transaction()` included. Through an injected `ConnectionInterface` the rule allows only the read of another module's data (ISO-007), a read-only query that touches no table, such as `select 1` in a health check, transactions (MD-036) and `raw()`.
- **PERS-009:** event discovery that is switched on (`shouldDiscoverEvents()`, `withEvents(discover: ...)`). The check reads only the `$listen` property, and reports an empty one too.

`LARAVEL_TEMPLATE_GATES=1 python3 -m unittest tests.test_gates` also builds one product with a breaking class per rule and asserts that PHPArkitect and PHPStan name each rule against its class. Correct spellings (`CORRECT_CLASSES`) sit next to them, and no Kanon check may report one.

## Refresh `composer.lock`

`template/composer.lock` is committed so a fresh clone installs the same versions. `new-repo.py` rewrites its `content-hash` for the new package name. After changing `template/composer.json`, run `composer update` in a generated repository and copy its `composer.lock` back.

## License

This repository is under the [MIT license](LICENSE). The license applies from the commit that adds it, and earlier versions of the Docker files in the history are not covered by it.

Third-party material and its notices are listed in `template/THIRD_PARTY_NOTICES.md`, which every product gets. The Kanon rule copies in `template/.ai/rules/` and the Kanon skill folders in `template/.claude/skills/` come from [codysseydev/codyssey-skills](https://github.com/codysseydev/codyssey-skills), which has the same license and copyright holder.

A repository made with `new-repo.py` gets no `LICENSE` file. It inherits `"license": "proprietary"` in `composer.json`, and its owner chooses the license.
