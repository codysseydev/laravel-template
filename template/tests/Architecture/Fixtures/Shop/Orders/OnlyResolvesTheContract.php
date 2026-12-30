<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Contracts\Container\Container;
use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

/**
 * Another class in the file. Its binding does not count for the provider.
 */
final class BindsBesideTheProvider
{
    public function register(Container $app): void
    {
        $app->bind(ReadsOrders::class, OrdersReader::class);
    }
}

final class OnlyResolvesTheContract extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(CountsOrders::class, OrdersReader::class);
        $this->app->make(ReadsOrders::class);
    }
}
