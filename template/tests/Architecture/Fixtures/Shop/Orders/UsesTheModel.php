<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\Invoice;

final readonly class UsesTheModel
{
    public function __construct(public Invoice $invoice) {}
}
