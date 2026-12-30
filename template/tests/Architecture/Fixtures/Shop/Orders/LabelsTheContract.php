<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

/**
 * Known limit: any call named bind() passes, also on an object that is not the container.
 */
final class LabelsTheContract extends ServiceProvider
{
    public function register(): void
    {
        new Labels()->bind(ReadsOrders::class, OrdersReader::class);
    }
}
