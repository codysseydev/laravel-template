"""Gate run: generate repositories whose namespaces sort before and after Illuminate, Framework and
Tests, then run the whole .factory/recipe.yml (setup, five checks, teardown) on each and assert that Composer does
not report the lock file as out of date. Then generate two more
repositories, one with the default namespace and one with a custom one, and assert that route:list and make:class
find the application namespace, that Blade components and markdown mail render, and that event discovery
registers no listener (the last one only where a Listeners module exists). Then generate a sixth repository with
a breaking class per compiled Kanon rule and assert that PHPArkitect and PHPStan report each rule and leave the
correct spellings alone. The same repository has imports between two modules, and PHPArkitect must report the
banned ones only. Two more repositories are made with the test-only kit features of tests/fixtures/kit, one of them
with a hidden feature and with two features that change the same files of template/: the whole recipe passes on them,
the lock file is current, every address of a selected or added feature answers, and the address of a feature that was
not selected answers 404. That makes eight repositories.

Needs Docker, so it only runs when LARAVEL_TEMPLATE_GATES=1:
    LARAVEL_TEMPLATE_GATES=1 python3 -m unittest tests.test_gates -v"""
import importlib.util, json, os, re, subprocess, sys, tempfile, time, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import git_settings  # turns off the background maintenance of Git
import kit_fixture

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(REPO, "scripts", "new-repo.py")

# The slugs name the Compose projects (<slug>-factory). They carry the `laravel-` prefix so they do not clash with
# the gate run of symfony-template.
CASES = [
    ("Aardvark Works", "laravel-aardvark-works", None),
    ("Zebra Desk", "laravel-zebra-desk", None),
    ("Session Pack Tracker", "laravel-session-pack-tracker", "Clients,Packs,Bookings"),
]


def parse_recipe(path):
    """Reads the restricted recipe shape: sections, `- name:` lines and one-line `run:` lines."""
    steps, section, name = [], None, None
    with open(path, encoding="utf-8") as f:
        for line in f.read().splitlines():
            if re.fullmatch(r"(setup|checks|teardown):", line):
                section = line[:-1]
            elif m := re.fullmatch(r"  - name: (.+)", line):
                name = m.group(1)
            elif m := re.fullmatch(r"    run: (.+)", line):
                steps.append((section, name, m.group(1)))
    return steps


@unittest.skipUnless(os.environ.get("LARAVEL_TEMPLATE_GATES") == "1", "set LARAVEL_TEMPLATE_GATES=1 to run the Docker gate run")
class GateRunTest(unittest.TestCase):
    def run_case(self, name, slug, modules, features=None, statuses=None):
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, slug)
            if features:
                made = kit_fixture.create(repo, "--features", features, allow_hidden=True, name=name, slug=slug)
                self.assertEqual(made.code, 0, made.out + made.err)
            else:
                cmd = [sys.executable, SCRIPT, "--name", name, "--slug", slug, "--pitch", "Template self-test.", "--target", repo]
                if modules:
                    cmd += ["--modules", modules]
                made = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
            failures, table = [], []
            try:
                for section, step, command in parse_recipe(os.path.join(repo, ".factory", "recipe.yml")):
                    if section == "teardown":
                        continue
                    start = time.time()
                    r = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True)
                    table.append(f"{slug} {section}/{step}: exit {r.returncode} in {time.time() - start:.1f}s")
                    if r.returncode != 0:
                        failures.append(f"{section}/{step}\n{(r.stdout + r.stderr)[-2000:]}")
                        if section == "setup":
                            break
                if not failures:
                    failures += self.lock_faults(repo)
                if statuses and not failures:
                    found, output = self.statuses(repo, statuses)
                    table.append(f"{slug} statuses: {found}")
                    if found != statuses:
                        failures.append(f"statuses: expected {statuses}, got {found}\n{output[-2000:]}")
            finally:
                for section, step, command in parse_recipe(os.path.join(repo, ".factory", "recipe.yml")):
                    if section == "teardown":
                        subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True)
                # vendor/ is owned by the container user on some hosts; remove it through Docker-free chmod
                subprocess.run(["chmod", "-R", "u+w", repo], capture_output=True)
            print("\n".join(table))
            self.assertEqual(failures, [], "\n".join(failures))

    def in_container(self, repo, command):
        """Runs a command in the PHP container of the product, as the recipe does."""
        recipe = parse_recipe(os.path.join(repo, ".factory", "recipe.yml"))
        prefix = next(c for s, n, c in recipe if n == "arkitect").rsplit(" composer ", 1)[0]
        return subprocess.run(f"{prefix} {command}", shell=True, cwd=repo, capture_output=True, text=True)

    def lock_faults(self, repo):
        """`composer install` only warns about a lock file that is out of date and exits 0. `composer validate` exits 2."""
        r = self.in_container(repo, "composer validate --no-check-publish")
        return [] if r.returncode == 0 else [f"composer validate: exit {r.returncode}\n{(r.stdout + r.stderr)[-2000:]}"]

    def statuses(self, repo, addresses):
        """Asks the application of the product for each address and returns the status codes and the whole output."""
        with open(os.path.join(repo, "check.php"), "w", encoding="utf-8") as f:
            f.write("<?php\nrequire __DIR__.'/vendor/autoload.php';\n"
                    "$app = require __DIR__.'/bootstrap/app.php';\n"
                    "$kernel = $app->make(Illuminate\\Contracts\\Http\\Kernel::class);\n"
                    "foreach (array_slice($argv, 1) as $address) {\n"
                    "    $response = $kernel->handle(Illuminate\\Http\\Request::create('/'.$address));\n"
                    "    echo 'status '.$address.' '.$response->getStatusCode().PHP_EOL;\n"
                    "}\n")
        r = self.in_container(repo, f"php check.php {' '.join(addresses)}")
        found = re.findall(r"^status (\S+) (\d+)$", r.stdout, re.M)
        return {address: int(code) for address, code in found}, r.stdout + r.stderr

    def test_aardvark_works_namespace_sorts_before_illuminate(self):
        self.run_case(*CASES[0])

    def test_zebra_desk_namespace_sorts_after_framework_and_tests(self):
        self.run_case(*CASES[1])

    def test_session_pack_tracker_with_three_modules(self):
        self.run_case(*CASES[2])

    def test_kit_notes_with_an_added_feature(self):
        self.run_case("Kit Notes", "laravel-kit-notes", None, features="test-notes,test-polls,test-stamps",
                      statuses={"api/notes": 200, "api/tags": 200, "api/polls": 200, "api/stamps": 200})

    def test_kit_tags_without_the_feature_that_needs_it(self):
        self.run_case("Kit Tags", "laravel-kit-tags", None, features="test-tags",
                      statuses={"api/tags": 200, "api/notes": 404, "api/stamps": 404})


@unittest.skipUnless(os.environ.get("LARAVEL_TEMPLATE_GATES") == "1", "set LARAVEL_TEMPLATE_GATES=1 to run the Docker gate run")
class ApplicationNamespaceTest(unittest.TestCase):
    """Laravel's Application::getNamespace() reads composer.json autoload.psr-4 for an entry whose path is the
    app path. A product has no app/ folder, so route:list and every make:* command failed with "Unable to detect
    application namespace" until bootstrap/app.php set the app path to the namespace folder. The database services
    are not started: none of these commands connect."""

    CASES = [
        ("Sample Product", "laravel-route-list-default", None, None, "SampleProduct"),
        ("Zebra Desk", "laravel-route-list-custom", "Orders,Listeners", "Zed", "Zed"),
    ]

    def artisan(self, repo, slug, command):
        prefix = (f'docker compose -p {slug}-factory -f docker-compose.factory.yml run --rm -T --no-deps '
                  f'--user "$(id -u):$(id -g)" php')
        r = subprocess.run(f"{prefix} {command}", shell=True, cwd=repo, capture_output=True, text=True)
        return r, ANSI.sub("", r.stdout + r.stderr)

    def check_case(self, name, slug, modules, namespace, expected):
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, slug)
            cmd = [sys.executable, SCRIPT, "--name", name, "--slug", slug, "--pitch", "Template self-test.", "--target", repo]
            if modules:
                cmd += ["--modules", modules]
            if namespace:
                cmd += ["--namespace", namespace]
            made = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
            failures = []

            def expect(label, command, wanted=None):
                r, text = self.artisan(repo, slug, command)
                if r.returncode != 0:
                    failures.append(f"{label}: exit {r.returncode}\n{text[-1500:]}")
                elif wanted and wanted not in text:
                    failures.append(f"{label}: exit 0 but {wanted!r} is missing\n{text[-1500:]}")

            try:
                setup = {n: c for s, n, c in parse_recipe(os.path.join(repo, ".factory", "recipe.yml")) if s == "setup"}
                for step, command in (("build", setup["build"]),
                                      ("install", setup["install"].replace(" run --rm -T", " run --rm -T --no-deps"))):
                    r = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, f"setup/{step}\n{(r.stdout + r.stderr)[-2000:]}")
                expect("env", "sh -c 'cp -n .env.example .env; php artisan key:generate --force'")
                route = "api/health/status"
                expect("route:list", "php artisan route:list", route)
                expect("route:list after route:cache", "sh -c 'php artisan route:cache && php artisan route:list'", route)
                expect("route:list after route:cache and config:cache",
                       "sh -c 'php artisan config:cache && php artisan route:list'", route)
                expect("clear", "sh -c 'php artisan route:clear && php artisan config:clear'")
                expect("make:class", "php artisan make:class Orders/Example")
                made_file = os.path.join(repo, expected, "Orders", "Example.php")
                if not os.path.isfile(made_file):
                    failures.append(f"make:class did not write {expected}/Orders/Example.php")
                else:
                    with open(made_file, encoding="utf-8") as f:
                        if f"namespace {expected}\\Orders;" not in f.read():
                            failures.append("make:class wrote the wrong namespace")
                if os.path.exists(os.path.join(repo, "app")):
                    failures.append("an app/ folder was created")
                self.check_rendering_and_events(repo, slug, expected, expect, failures)
            finally:
                subprocess.run(f"docker compose -p {slug}-factory -f docker-compose.factory.yml down -v --remove-orphans",
                               shell=True, cwd=repo, capture_output=True, text=True)
                subprocess.run(["chmod", "-R", "u+w", repo], capture_output=True)
            self.assertEqual(failures, [], "\n".join(failures))

    def check_rendering_and_events(self, repo, slug, expected, expect, failures):
        """Blade components and markdown mail asked for the namespace too. A module may be called Listeners,
        and event discovery is off, so a listener class in it is not registered by itself."""
        for path, text in {
            "resources/views/components/box.blade.php": "<b>{{ $slot }}</b>\n",
            "resources/views/mail/t.blade.php": "<x-mail::message>\n# Hi\n\nBody\n</x-mail::message>\n",
            "check.php": (
                "<?php\nrequire __DIR__.'/vendor/autoload.php';\n"
                "$app = require __DIR__.'/bootstrap/app.php';\n"
                "$app->make(Illuminate\\Contracts\\Console\\Kernel::class)->bootstrap();\n"
                "echo Illuminate\\Support\\Facades\\Blade::render('<x-box>blade-ok</x-box>');\n"
                "echo (new Illuminate\\Mail\\Mailable)->markdown('mail.t')->render();\n"
                "$ran = false;\n"
                "$app->make('events')->listen('ping', function () use (&$ran) { $ran = true; });\n"
                "$app->make('events')->dispatch('ping');\n"
                "echo $ran ? 'explicit-listener-ok' : 'explicit-listener-missing';\n"
            ),
        }.items():
            os.makedirs(os.path.dirname(os.path.join(repo, path)), exist_ok=True)
            with open(os.path.join(repo, path), "w", encoding="utf-8") as f:
                f.write(text)
        listeners = os.path.join(repo, expected, "Listeners")
        if os.path.isdir(listeners):
            os.makedirs(os.path.join(listeners, "Handle"), exist_ok=True)
            with open(os.path.join(listeners, "Handle", "PingListener.php"), "w", encoding="utf-8") as f:
                f.write(f"<?php\n\ndeclare(strict_types=1);\n\nnamespace {expected}\\Listeners\\Handle;\n\n"
                        "use Illuminate\\Auth\\Events\\Registered;\n\n"
                        "final class PingListener\n{\n    public function handle(Registered $event): void\n    {\n    }\n}\n")
            r, text = self.artisan(repo, slug, "php artisan event:list")
            if r.returncode != 0 or "PingListener" in text:
                failures.append(f"event:list: exit {r.returncode}, PingListener registered by discovery\n{text[-1500:]}")
        r, text = self.artisan(repo, slug, "php check.php")
        for wanted in ("blade-ok", "Body", "explicit-listener-ok"):
            if r.returncode != 0 or wanted not in text:
                failures.append(f"render check: exit {r.returncode}, {wanted!r} missing\n{text[-1500:]}")
                break

    def test_default_namespace(self):
        self.check_case(*self.CASES[0])

    def test_custom_namespace(self):
        self.check_case(*self.CASES[1])


NS = "Breach"
BREAKING_CLASSES = {
    "OrderHelper.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final class OrderHelper {}
""",
    "PaymentGateway.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

class PaymentGateway {}
""",
    "OrderReport.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Support\\Facades\\DB;

final class OrderReport
{
    public function count(): int
    {
        return DB::table('orders')->count();
    }
}
""",
    "ForbiddenController.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final readonly class ForbiddenController
{
    public function __invoke(): never
    {
        abort(403);
    }
}
""",
    "SaveOrderRequest.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Foundation\\Http\\FormRequest;

final class SaveOrderRequest extends FormRequest
{
    /**
     * @return array<string, string>
     */
    public function rules(): array
    {
        return $this->isMethod('POST') ? ['name' => 'required'] : [];
    }
}
""",
    "CancelOrderHandler.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final readonly class CancelOrderHandler
{
    public function handle(): never
    {
        abort(403);
    }
}
""",
    "RejectOrderHandler.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use RuntimeException;

final readonly class RejectOrderHandler
{
    public function handle(): never
    {
        throw new RuntimeException('rejected');
    }
}
""",
    "ShowOrderRequest.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Foundation\\Http\\FormRequest;

final class ShowOrderRequest extends FormRequest
{
    /**
     * @return array<string, string>
     */
    public function rules(): array
    {
        return [];
    }
}
""",
    "OrderWithCasts.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Database\\Eloquent\\Model;

final class OrderWithCasts extends Model
{
    /** @var array<string, string> */
    protected $casts = ['paid_at' => 'datetime'];
}
""",
    "OrderWithFillable.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Database\\Eloquent\\Model;

final class OrderWithFillable extends Model
{
    /** @var list<string> */
    protected $fillable = ['name'];
}
""",
    "OrderWithGuarded.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Database\\Eloquent\\Model;

final class OrderWithGuarded extends Model
{
    /** @var list<string> */
    protected $guarded = [];
}
""",
    "OrderWithEagerLoad.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Database\\Eloquent\\Model;

final class OrderWithEagerLoad extends Model
{
    /** @var list<string> */
    protected $with = ['lines'];
}
""",
    "ShowOrderController.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final readonly class ShowOrderController
{
    public function __invoke(OrderWithCasts $order): string
    {
        return (string) $order->getKey();
    }
}
""",
    "ListOrdersController.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final readonly class ListOrdersController
{
    /**
     * @return array<string, int>
     */
    public function __invoke(): array
    {
        return ['count' => 0];
    }
}
""",
    "CalculatesVat.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

trait CalculatesVat
{
    public function vat(int $net): int
    {
        return intdiv($net * 21, 100);
    }
}
""",
    "OrderStatusEnum.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

enum OrderStatusEnum
{
    case Open;
}
""",
    "OrderPlacedEvent.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final readonly class OrderPlacedEvent
{
    public function __construct(public OrderWithCasts $order) {}
}
""",
    "ExchangeRates.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final class ExchangeRates
{
    private static ?self $instance = null;

    public static function getInstance(): self
    {
        return self::$instance ??= new self();
    }
}
""",
    "broken-routes.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Support\\Facades\\Route;

Route::get('orders/{order}', ShowOrderController::class)->middleware('abilities:orders.read');
Route::get('orders', ListOrdersController::class)->middleware(['auth', 'ability:orders.read,orders.write']);
""",
    "WriteOrderHandler.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Http\\Request;

final readonly class WriteOrderHandler
{
    public function handle(ShowOrderRequest $input, Request $request, OrderWithCasts $order): void
    {
        OrderWithCasts::query()->create($input->validated());
        $order->update($request->all());
        $order->fill([...$input->validated(), 'status' => 'open']);
    }
}
""",
    "OrderWithRelation.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Database\\Eloquent\\Model;
use Illuminate\\Database\\Eloquent\\Relations\\HasMany;

final class OrderWithRelation extends Model
{
    /** @return HasMany<OrderWithCasts, $this> */
    public function lines()
    {
        return $this->hasMany(OrderWithCasts::class);
    }
}
""",
    "OrderObserver.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

final readonly class OrderObserver
{
    public function saved(OrderWithCasts $order): void
    {
        $order->setAttribute('total', 0);
        $order->save();
    }
}
""",
    "OrderWithModelEvent.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Database\\Eloquent\\Model;

final class OrderWithModelEvent extends Model
{
    protected static function booted(): void
    {
        self::created(function (self $order): void {
            $order->save();
        });
    }
}
""",
    "OrderEventServiceProvider.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Broken;

use Illuminate\\Foundation\\Support\\Providers\\EventServiceProvider;

final class OrderEventServiceProvider extends EventServiceProvider
{
    /** @var array<string, list<string>> */
    protected $listen = [OrderPlacedEvent::class => [OrderReport::class]];
}
""",
}

# Correct spellings of the rules whose check follows a value, a comment or a type. No Kanon check may report them.
CORRECT_CLASSES = {
    "correct-routes.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

use Illuminate\\Support\\Facades\\Route;

Route::get('orders/{order}', FindOrderController::class)->middleware('abilities:'.OrderAbility::READ);
Route::get('orders', FindOrderController::class)->middleware(['auth', sprintf('ability:%s,%s', OrderAbility::READ, OrderAbility::WRITE)]);
Route::get('order-counts', FindOrderController::class)->middleware('throttle:60,1');
""",
    "OrderAbility.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

final readonly class OrderAbility
{
    public const string READ = 'orders.read';

    public const string WRITE = 'orders.write';
}
""",
    "FindOrderController.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

use Illuminate\\Http\\Response;

final readonly class FindOrderController
{
    public function __invoke(int $order): Response
    {
        return new Response((string) $order);
    }
}
""",
    "WriteOrderHandler.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

use Breach\\Orders\\Broken\\ShowOrderRequest;
use Illuminate\\Http\\Request;

final readonly class WriteOrderHandler
{
    public function handle(ShowOrderRequest $input, Request $request, Order $order, OrderArchive $archive): void
    {
        Order::query()->create(['title' => $input->validated('title'), 'address' => $request->input('address')]);
        $order->update($request->only(['title']));
        $order->fill(['title' => $request->string('title')->toString(), ...['status' => 'open']]);
        $archive->create($input->validated());
        $archive->update($request->all());
    }
}
""",
    "OrderArchive.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

final readonly class OrderArchive
{
    /** @param array<array-key, mixed> $input */
    public function create(array $input): int
    {
        return count($input);
    }

    /** @param array<array-key, mixed> $input */
    public function update(array $input): int
    {
        return count($input);
    }
}
""",
    "Order.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

use Illuminate\\Database\\Eloquent\\Builder;
use Illuminate\\Database\\Eloquent\\Model;
use Illuminate\\Database\\Eloquent\\Relations\\BelongsTo;
use Illuminate\\Database\\Eloquent\\Relations\\HasMany;

final class Order extends Model
{
    /** @return HasMany<self, $this> */
    public function lines(): HasMany
    {
        return $this->hasMany(self::class);
    }

    /** @return BelongsTo<self, $this> */
    public function parent(): BelongsTo
    {
        return $this->belongsTo(self::class);
    }

    /**
     * @param  Builder<self>  $query
     * @return Builder<self>
     */
    public function openOrders($query)
    {
        return $query->where('status', 'open');
    }

    protected static function booted(): void
    {
        self::saving(function (self $order): void {
            $order->setAttribute('total', 0);
        });
        self::created(fn (self $order): bool => (new self)->save());
    }
}
""",
    "OrderObserver.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

final readonly class OrderObserver
{
    public function saving(Order $order): void
    {
        $order->setAttribute('total', 0);
    }

    public function created(Order $order): void
    {
        $line = new Order;
        $line->setAttribute('parent_id', $order->getKey());
        $line->save();
    }
}
""",
    "drop_order_notes.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

use Illuminate\\Database\\Migrations\\Migration;
use Illuminate\\Support\\Facades\\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::drop('order_notes');
    }

    public function down(): void
    {
        // drop() of the notes table cannot be undone. The PERS-001 check reads this reason as code, so it is left out.
    }
};
""",
    "OrdersServiceProvider.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Correct;

use Breach\\Orders\\Broken\\OrderPlacedEvent;
use Breach\\Orders\\Broken\\OrderReport;
use Illuminate\\Contracts\\Events\\Dispatcher;
use Illuminate\\Support\\ServiceProvider;

final class OrdersServiceProvider extends ServiceProvider
{
    public function boot(Dispatcher $events): void
    {
        $events->listen(OrderPlacedEvent::class, OrderReport::class);
    }
}
""",
}

# Imports between two modules, in production code and in module tests. Paths are relative to the namespace folder.
MODULE_IMPORTS = {
    "Health/Probe/ReadsOpenOrders.php": """<?php

declare(strict_types=1);

namespace Breach\\Health\\Probe;

interface ReadsOpenOrders
{
    public function count(): int;
}
""",
    "Health/Probe/ProbeFailed.php": """<?php

declare(strict_types=1);

namespace Breach\\Health\\Probe;

use Framework\\Events\\PublishedEvent;

final readonly class ProbeFailed implements PublishedEvent
{
    public function __construct(public int $probeId) {}
}
""",
    "Orders/Probe/OpenOrdersReader.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Probe;

use Breach\\Health\\Probe\\ReadsOpenOrders;

final readonly class OpenOrdersReader implements ReadsOpenOrders
{
    public function count(): int
    {
        return 0;
    }
}
""",
    "Orders/Probe/PausesOrders.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Probe;

use Breach\\Health\\Probe\\ProbeFailed;

final readonly class PausesOrders
{
    public function handle(ProbeFailed $event): void {}
}
""",
    "Orders/Probe/AsksForOpenOrders.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Probe;

use Breach\\Health\\Probe\\ReadsOpenOrders;

final readonly class AsksForOpenOrders
{
    public function __construct(public ReadsOpenOrders $orders) {}
}
""",
    "Orders/Probe/Tests/PausesOrdersTest.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Probe\\Tests;

use Breach\\Health\\Probe\\ProbeFailed;
use Breach\\Orders\\Probe\\PausesOrders;
use PHPUnit\\Framework\\TestCase;

final class PausesOrdersTest extends TestCase
{
    public function test_it_takes_the_event(): void
    {
        new PausesOrders()->handle(new ProbeFailed(1));
    }
}
""",
    "Orders/Probe/Tests/ReportsStatusTest.php": """<?php

declare(strict_types=1);

namespace Breach\\Orders\\Probe\\Tests;

use Breach\\Health\\GetStatus\\GetStatusQuery;
use PHPUnit\\Framework\\TestCase;

final class ReportsStatusTest extends TestCase
{
    public function test_it_asks_for_the_status(): void
    {
        self::assertInstanceOf(GetStatusQuery::class, new GetStatusQuery);
    }
}
""",
}
# Class => the class of the other module it must not name.
BANNED_IMPORTS = {
    "Breach\\Orders\\Probe\\AsksForOpenOrders": {"Breach\\Health\\Probe\\ReadsOpenOrders"},
    "Breach\\Orders\\Probe\\Tests\\ReportsStatusTest": {"Breach\\Health\\GetStatus\\GetStatusQuery"},
}

# Every compiled PHPStan rule needs a breaking class above. One entry per file and identifier; a rule with sub-checks
# (MD-002 fillable and guarded, MD-017 backing, case names and the Enum suffix) has one entry per sub-check.
EXPECTED_PHPSTAN = (
    ("ForbiddenController.php", "kanon.AUTH004.1", "AUTH-004:"),
    ("SaveOrderRequest.php", "kanon.HTTP009.1", "HTTP-009:"),
    ("CancelOrderHandler.php", "kanon.MD032.4", "MD-032:"),
    ("RejectOrderHandler.php", "kanon.MD032.1", "MD-032:"),
    ("ShowOrderRequest.php", "kanon.AUTH005.1", "AUTH-005:"),
    ("ShowOrderController.php", "kanon.HTTP004.1", "HTTP-004:"),
    ("ListOrdersController.php", "kanon.HTTP018.1", "HTTP-018:"),
    ("OrderWithCasts.php", "kanon.MD001.1", "MD-001:"),
    ("OrderWithFillable.php", "kanon.MD002.1", "MD-002:"),
    ("OrderWithGuarded.php", "kanon.MD002.2", "MD-002:"),
    ("CalculatesVat.php", "kanon.MD012.1", "MD-012:"),
    ("OrderStatusEnum.php", "kanon.MD017.1", "MD-017:"),
    ("OrderStatusEnum.php", "kanon.MD017.2", "MD-017:"),
    ("OrderStatusEnum.php", "kanon.MD017.3", "MD-017:"),
    ("OrderPlacedEvent.php", "kanon.MD022.1", "MD-022:"),
    ("OrderWithEagerLoad.php", "kanon.PERF003.1", "PERF-003:"),
    ("ExchangeRates.php", "kanon.PHP002.1", "PHP-002:"),
    ("broken-routes.php", "kanon.AUTH006.1", "AUTH-006:"),
    ("broken-routes.php", "kanon.AUTH006.2", "AUTH-006:"),
    ("WriteOrderHandler.php", "kanon.HTTP015.1", "HTTP-015:"),
    ("WriteOrderHandler.php", "kanon.HTTP015.2", "HTTP-015:"),
    ("WriteOrderHandler.php", "kanon.HTTP015.3", "HTTP-015:"),
    ("OrderWithRelation.php", "kanon.MD004.1", "MD-004:"),
    ("OrderObserver.php", "kanon.MD008.1", "MD-008:"),
    ("OrderWithModelEvent.php", "kanon.MD008.2", "MD-008:"),
    ("OrderEventServiceProvider.php", "kanon.PERS009.1", "PERS-009:"),
)
EXPECTED_ARKITECT = (("ARCH-014", "OrderHelper"), ("INT-008", "PaymentGateway"), ("MD-010", "OrderReport"))

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def output_of(run):
    return f"exit {run.returncode}\n--- stdout ---\n{run.stdout}\n--- stderr ---\n{run.stderr}"


def phpstan_findings(run):
    """The findings in PHPStan's JSON report: {folder/file name: [(identifier, message, line)]}. Fails with the whole output
    when there is no such report, for example because PHPStan crashed."""
    found = {}
    try:
        report = json.loads(run.stdout[run.stdout.index("{"):])
        for path, entry in report["files"].items():
            for m in entry["messages"]:
                found.setdefault("/".join(path.split("/")[-2:]), []).append((m.get("identifier"), m["message"], m["line"]))
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise AssertionError(f"PHPStan printed no report with findings per file ({e!r}): {output_of(run)}") from e
    return found


class PhpstanFindingsTest(unittest.TestCase):
    """Reads canned PHPStan output, so it needs no Docker."""

    def run_of(self, stdout):
        return subprocess.CompletedProcess("phpstan", 255, stdout, "PHP Fatal error: Allowed memory size exhausted")

    def test_findings_are_read_after_other_output(self):
        run = self.run_of("Note: Using configuration file\n" + json.dumps({"files": {"/app/Orders/A.php": {"messages": [
            {"message": "AUTH-004: no abort", "line": 9, "identifier": "kanon.AUTH004.1"}, {"message": "Other", "line": 3}]}}}))
        self.assertEqual({"Orders/A.php": [("kanon.AUTH004.1", "AUTH-004: no abort", 9), (None, "Other", 3)]}, phpstan_findings(run))

    def test_output_that_is_no_report_shows_what_the_tool_printed(self):
        for stdout in ("", "Segmentation fault", "in {closure}() on line 3", '{"files": {"a.php"', '{"totals": {}}',
                       '{"files": [], "errors": ["Class not found"]}', '{"files": {"a.php": {}}}'):
            with self.subTest(stdout):
                with self.assertRaises(AssertionError) as raised:
                    phpstan_findings(self.run_of(stdout))
                self.assertIn("exit 255", str(raised.exception))
                self.assertIn(stdout, str(raised.exception))
                self.assertIn("Allowed memory size exhausted", str(raised.exception))


@unittest.skipUnless(os.environ.get("LARAVEL_TEMPLATE_GATES") == "1", "set LARAVEL_TEMPLATE_GATES=1 to run the Docker gate run")
class KanonCompiledChecksTest(unittest.TestCase):
    """One product with one breaking class per compiled Kanon rule in a scanned module folder. A non-zero exit
    proves nothing here (ClassShapeRules or level max could cause it), so the output must name each rule and
    the class or file that breaks it."""

    def compose(self, repo, command):
        recipe = parse_recipe(os.path.join(repo, ".factory", "recipe.yml"))
        prefix = next(c for s, n, c in recipe if n == "arkitect").rsplit(" composer ", 1)[0]
        return subprocess.run(f"{prefix} {command}", shell=True, cwd=repo, capture_output=True, text=True)

    def test_each_compiled_rule_reports_its_breaking_class(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "breach")
            made = subprocess.run([sys.executable, SCRIPT, "--name", NS, "--slug", "laravel-breach", "--pitch", "Breach proof.",
                                   "--target", repo, "--modules", "Orders"], capture_output=True, text=True)
            self.assertEqual(made.returncode, 0, made.stdout + made.stderr)
            for folder, classes in (("Broken", BREAKING_CLASSES), ("Correct", CORRECT_CLASSES)):
                os.makedirs(os.path.join(repo, NS, "Orders", folder))
                for name, text in classes.items():
                    with open(os.path.join(repo, NS, "Orders", folder, name), "w", encoding="utf-8") as f:
                        f.write(text)
            for path, text in MODULE_IMPORTS.items():
                os.makedirs(os.path.dirname(os.path.join(repo, NS, path)), exist_ok=True)
                with open(os.path.join(repo, NS, path), "w", encoding="utf-8") as f:
                    f.write(text)
            try:
                for section, step, command in parse_recipe(os.path.join(repo, ".factory", "recipe.yml")):
                    if section == "setup":
                        r = subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True)
                        self.assertEqual(r.returncode, 0, f"setup/{step}\n{(r.stdout + r.stderr)[-2000:]}")
                arkitect = self.compose(repo, "composer arkitect")
                phpstan = self.compose(repo, "vendor/bin/phpstan analyse --memory-limit=2G --no-progress --error-format=json")
                version = self.compose(repo, "vendor/bin/phpstan --version").stdout.strip()
            finally:
                for section, step, command in parse_recipe(os.path.join(repo, ".factory", "recipe.yml")):
                    if section == "teardown":
                        subprocess.run(command, shell=True, cwd=repo, capture_output=True, text=True)
                subprocess.run(["chmod", "-R", "u+w", repo], capture_output=True)
        text = ANSI.sub("", arkitect.stdout + arkitect.stderr)
        print(f"\n{version}\n--- arkitect (exit {arkitect.returncode}) ---\n{text}")
        self.assertNotEqual(arkitect.returncode, 0, output_of(arkitect))
        blocks = {}
        for block in re.split(r"\n(?=\S+ has \d+ violations)", text):
            m = re.match(r"(\S+) has \d+ violations", block)
            if m:
                blocks[m.group(1)] = block
        for rule, cls in EXPECTED_ARKITECT:
            body = blocks.get(f"{NS}\\Orders\\Broken\\{cls}", "")
            self.assertIn(f"because {rule}:", body, f"{rule} not reported against {cls}\n{output_of(arkitect)}")
        imports = {cls: set(re.findall(r"depends on (Breach\\[\w\\]+)", body)) for cls, body in blocks.items()}
        self.assertEqual(BANNED_IMPORTS, {cls: names for cls, names in imports.items() if names}, output_of(arkitect))

        self.assertNotEqual(phpstan.returncode, 0, output_of(phpstan))
        found = phpstan_findings(phpstan)
        print("--- phpstan ---")
        for name, items in sorted(found.items()):
            for item in items:
                print(f"{name}:{item[2]} {item[0]} {item[1][:90]}")
        for name, identifier, prefix in EXPECTED_PHPSTAN:
            items = found.get(f"Broken/{name}", [])
            carrying = [i for i in items if i[0] == identifier]
            self.assertTrue(carrying, f"{name}: {items}\n{output_of(phpstan)}")
            self.assertTrue(any(prefix in i[1] for i in carrying), f"{name}: {items}\n{output_of(phpstan)}")
        # no Kanon check reports a correct spelling, in either tool
        self.assertEqual([], [(path, i) for path, items in found.items() for i in items
                              if path.startswith("Correct/") and (i[0] or "").startswith("kanon.")])
        for cls, body in blocks.items():
            if cls.startswith(f"{NS}\\Orders\\Correct\\"):
                self.assertNotRegex(body, r"because [A-Z]+-\d+:", cls)
        # the clash fixed upstream: abort(403) in a controller is AUTH-004 only, abort() in a handler is MD-032 only
        self.assertFalse(any((i[0] or "").startswith("kanon.MD032") for i in found["Broken/ForbiddenController.php"]))
        self.assertFalse(any((i[0] or "").startswith("kanon.AUTH004") for i in found["Broken/CancelOrderHandler.php"]))


class CompiledRulesHaveBreachesTest(unittest.TestCase):
    """No compiled rule may go without a breaking class. Needs no Docker."""

    def test_expected_rule_ids_are_the_compiled_ones(self):
        spec = importlib.util.spec_from_file_location("compile_kanon_checks", os.path.join(REPO, "scripts", "compile-kanon-checks.py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        compiled = {tool: set(rules) for tool, _, rules in module.TARGETS}
        expected = {"phparkitect": {rule for rule, _ in EXPECTED_ARKITECT},
                    "phpstan": {re.sub(r"kanon\.([A-Z]+)(\d+)\.\d+", r"\1-\2", i) for _, i, _ in EXPECTED_PHPSTAN}}
        self.assertEqual(compiled, expected)
        for name, identifier, _ in EXPECTED_PHPSTAN:
            self.assertIn(name, BREAKING_CLASSES, identifier)


if __name__ == "__main__":
    unittest.main()
