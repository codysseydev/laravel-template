<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\Facades\Event;
use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsInvoiceOwner;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class WiresInOtherWays extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bindIf(ReadsOrders::class, OrdersReader::class);
        $this->app->singletonIf(ReadsOrderCount::class, OrderCounter::class);
        $this->app->scopedIf(ReadsInvoiceOwner::class, InvoiceOwnerReader::class);
    }

    public function boot(): void
    {
        Event::listen(InvoicePaid::class, MarksOrderPaid::class);
    }
}
