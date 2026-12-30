<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

/**
 * Known limit: the binding has to name the class that implements the interface.
 */
final class BindsThroughAMaker extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(ReadsOrders::class, static fn (): object => OrdersReaderMaker::make());
    }
}
