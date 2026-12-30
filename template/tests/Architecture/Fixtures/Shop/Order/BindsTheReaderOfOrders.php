<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Order;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;
use Tests\Architecture\Fixtures\Shop\Orders\OrdersReader;

final class BindsTheReaderOfOrders extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(ReadsOrders::class, OrdersReader::class);
    }
}
