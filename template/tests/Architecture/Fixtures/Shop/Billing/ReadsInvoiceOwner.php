<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

interface ReadsInvoiceOwner
{
    public function ownerOf(Invoice $invoice, InvoiceStatus $status): int;
}
