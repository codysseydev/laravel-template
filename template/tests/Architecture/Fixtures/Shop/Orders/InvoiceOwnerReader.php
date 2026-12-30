<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\Invoice;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceStatus;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsInvoiceOwner;

final readonly class InvoiceOwnerReader implements ReadsInvoiceOwner
{
    public function ownerOf(Invoice $invoice, InvoiceStatus $status): int
    {
        return 1;
    }
}
