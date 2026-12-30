<?php

declare(strict_types=1);

namespace Framework\Providers\Tests;

use Framework\Providers\AppServiceProvider;
use Illuminate\Database\Eloquent\MassAssignmentException;
use Illuminate\Database\Eloquent\MissingAttributeException;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\LazyLoadingViolationException;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Log\Events\MessageLogged;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\Attributes\Test;
use Tests\TestCase;

final class AppServiceProviderTest extends TestCase
{
    use RefreshDatabase;

    #[Test]
    public function it_unguards_models(): void
    {
        self::assertTrue(Model::isUnguarded());
    }

    #[Test]
    public function it_logs_a_lazy_load_in_production_and_still_loads_the_relation(): void
    {
        $this->bootProviderIn('production');
        $warnings = [];
        $this->app['events']->listen(MessageLogged::class, static function (MessageLogged $message) use (&$warnings): void {
            $warnings[] = [$message->level, $message->context];
        });

        $related = $this->twoRows()[0]->sameExpiration;

        self::assertCount(2, $related);
        self::assertSame([['warning', ['model' => CacheRow::class, 'relation' => 'sameExpiration']]], $warnings);
    }

    #[Test]
    #[DataProvider('environments')]
    public function it_throws_on_a_missing_attribute(string $environment): void
    {
        $this->bootProviderIn($environment);
        $row = $this->twoRows()[0];

        $this->expectException(MissingAttributeException::class);

        $row->getAttribute('absent');
    }

    #[Test]
    #[DataProvider('environments')]
    public function it_throws_on_a_discarded_attribute(string $environment): void
    {
        $this->bootProviderIn($environment);
        Model::reguard();

        try {
            $this->expectException(MassAssignmentException::class);

            // Partly fillable: a model that allows nothing throws even without strict mode.
            (new CacheRow)->fillable(['key'])->fill(['key' => 'first', 'absent' => 'dropped']);
        } finally {
            Model::unguard();
        }
    }

    #[Test]
    public function it_throws_on_a_lazy_load_outside_production(): void
    {
        $this->bootProviderIn('testing');
        $row = $this->twoRows()[0];

        $this->expectException(LazyLoadingViolationException::class);

        $row->getRelationValue('sameExpiration');
    }

    /**
     * @return array<string, array{string}>
     */
    public static function environments(): array
    {
        return ['production' => ['production'], 'testing' => ['testing']];
    }

    /**
     * Boots the provider from a clean state, so that what the application's own
     * boot left behind cannot make a test pass.
     */
    private function bootProviderIn(string $environment): void
    {
        Model::shouldBeStrict(false);
        Model::handleLazyLoadingViolationUsing(null);
        $this->app->detectEnvironment(static fn (): string => $environment);

        $this->app->register(AppServiceProvider::class, force: true);
    }

    /**
     * Two rows, because Eloquent watches for lazy loading only when one query
     * returns more than one model.
     *
     * @return list<CacheRow>
     */
    private function twoRows(): array
    {
        CacheRow::query()->insert([
            ['key' => 'first', 'value' => 'one', 'expiration' => 1],
            ['key' => 'second', 'value' => 'two', 'expiration' => 1],
        ]);

        return array_values(CacheRow::query()->orderBy('key')->get()->all());
    }
}
