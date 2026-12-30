<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;

interface DescribesAListener
{
    public function handle(InvoicePaid $event): void;
}
