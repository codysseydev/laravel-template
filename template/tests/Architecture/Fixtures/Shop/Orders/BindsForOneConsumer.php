<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

/**
 * Known limit: the check does not read when()->needs()->give(). Write bind() instead.
 */
final class BindsForOneConsumer extends ServiceProvider
{
    public function register(): void
    {
        $this->app->when(OrderCounter::class)->needs(ReadsOrders::class)->give(OrdersReader::class);
    }
}
