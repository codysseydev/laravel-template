<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Health\GetStatus\Tests;

use PHPUnit\Framework\Attributes\Test;
use Tests\TestCase;

final class GetStatusTest extends TestCase
{
    #[Test]
    public function it_reports_the_app_and_a_reachable_database(): void
    {
        $this->getJson(route('health.status.show'))
            ->assertOk()
            ->assertJsonPath('data.environment', 'testing')
            ->assertJsonPath('data.database_reachable', true);
    }

    #[Test]
    public function it_reports_an_unreachable_database(): void
    {
        config()->set('database.connections.unreachable', config()->array('database.connections.mysql'));
        config()->set('database.connections.unreachable.host', '127.0.0.1');
        config()->set('database.connections.unreachable.port', 1);
        config()->set('database.connections.unreachable.url', null);
        config()->set('database.connections.unreachable.unix_socket', '');
        config()->set('database.default', 'unreachable');

        $this->getJson(route('health.status.show'))
            ->assertOk()
            ->assertExactJson(['data' => [
                'app' => config('app.name'),
                'environment' => 'testing',
                'database_reachable' => false,
            ]]);
    }
}
