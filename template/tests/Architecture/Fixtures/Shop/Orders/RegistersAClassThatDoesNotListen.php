<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Contracts\Events\Dispatcher;
use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;

final class RegistersAClassThatDoesNotListen extends ServiceProvider
{
    public function boot(Dispatcher $events): void
    {
        $events->listen(InvoicePaid::class, OrderCounter::class);
    }
}
