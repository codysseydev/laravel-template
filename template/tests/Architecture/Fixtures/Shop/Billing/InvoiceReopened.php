<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

use Framework\Events\PublishedEvent;

/**
 * No production class of Orders handles it.
 */
final readonly class InvoiceReopened implements PublishedEvent
{
    public function __construct(public int $invoiceId) {}
}
