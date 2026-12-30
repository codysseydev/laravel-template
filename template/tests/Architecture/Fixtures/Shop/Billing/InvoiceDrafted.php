<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

/**
 * Not published: the marker is missing.
 */
final readonly class InvoiceDrafted
{
    public function __construct(public int $invoiceId) {}
}
