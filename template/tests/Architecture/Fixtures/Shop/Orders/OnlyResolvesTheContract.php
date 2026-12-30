<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class OnlyResolvesTheContract extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(CountsOrders::class, OrdersReader::class);
        $this->app->make(ReadsOrders::class);
    }
}
