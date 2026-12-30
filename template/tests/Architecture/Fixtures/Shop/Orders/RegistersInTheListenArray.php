<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Foundation\Support\Providers\EventServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;

final class RegistersInTheListenArray extends EventServiceProvider
{
    protected $listen = [InvoicePaid::class => [MarksOrderPaid::class]];
}
