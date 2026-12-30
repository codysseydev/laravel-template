<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use Tests\Architecture\Fixtures\Shop\Billing\Invoice;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceStatus;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsInvoiceOwner;

final readonly class FakeInvoiceOwner implements ReadsInvoiceOwner
{
    public function ownerOf(Invoice $invoice, InvoiceStatus $status): int
    {
        return 1;
    }
}
