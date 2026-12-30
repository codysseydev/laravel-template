<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;
use Throwable;

final readonly class MarksOrderPaid
{
    public function handle(InvoicePaid $event): void {}

    public function failed(InvoicePaid $event, Throwable $exception): void {}
}
