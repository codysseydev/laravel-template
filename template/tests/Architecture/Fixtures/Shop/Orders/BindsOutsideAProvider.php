<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Contracts\Container\Container;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final readonly class BindsOutsideAProvider
{
    public function __construct(private Container $app) {}

    public function register(): void
    {
        $this->app->bind(ReadsOrders::class, OrdersReader::class);
    }
}
