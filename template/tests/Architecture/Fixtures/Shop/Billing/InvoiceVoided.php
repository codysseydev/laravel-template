<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

use Framework\Events\PublishedEvent;

final readonly class InvoiceVoided implements PublishedEvent
{
    public function __construct(public int $invoiceId) {}
}
