<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class BindsAClosure extends ServiceProvider
{
    public function register(): void
    {
        $this->app->singleton(ReadsOrders::class, static fn (): ReadsOrders => new OrdersReader);
    }
}
