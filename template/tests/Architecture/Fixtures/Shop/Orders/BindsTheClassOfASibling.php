<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\EmptyOrders;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;

final class BindsTheClassOfASibling extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(ReadsOrderCount::class, EmptyOrders::class);
    }
}
