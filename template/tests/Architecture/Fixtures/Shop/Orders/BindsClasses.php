<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsInvoiceOwner;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class BindsClasses extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(ReadsOrders::class, OrdersReader::class);
        $this->app->scoped(ReadsOrderCount::class, OrderCounter::class);
        $this->app->instance(ReadsInvoiceOwner::class, new InvoiceOwnerReader);
    }
}
