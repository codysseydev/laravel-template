<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\Invoice;
use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceVoided;

final readonly class ListensAndNamesMore
{
    public function handle(InvoicePaid $event): void {}

    public function next(Invoice $invoice): InvoiceVoided
    {
        return new InvoiceVoided(1);
    }
}
