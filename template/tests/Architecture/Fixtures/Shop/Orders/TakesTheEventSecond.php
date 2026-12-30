<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;

final readonly class TakesTheEventSecond
{
    public function handle(int $id, InvoicePaid $event): void {}
}
