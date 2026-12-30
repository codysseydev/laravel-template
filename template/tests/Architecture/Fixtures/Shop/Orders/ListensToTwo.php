<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceVoided;

final readonly class ListensToTwo
{
    public function handle(InvoicePaid|InvoiceVoided $event): void {}
}
