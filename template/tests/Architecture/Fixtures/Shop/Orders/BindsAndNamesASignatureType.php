<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\OrderTotal;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class BindsAndNamesASignatureType extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(ReadsOrders::class, OrdersReader::class);
        $this->app->instance(OrderTotal::class, new OrderTotal(1));
    }
}
