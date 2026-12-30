<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class BindsInArrays extends ServiceProvider
{
    /** @var array<class-string, class-string> */
    public array $bindings = [ReadsOrders::class => OrdersReader::class];

    /** @var array<class-string, class-string> */
    public array $singletons = [ReadsOrderCount::class => OrderCounter::class];
}
