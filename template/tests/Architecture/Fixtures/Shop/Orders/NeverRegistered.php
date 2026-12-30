<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;

/**
 * Known limit: no provider registers this listener, and it passes.
 */
final readonly class NeverRegistered
{
    public function __invoke(InvoicePaid $event): void {}
}
