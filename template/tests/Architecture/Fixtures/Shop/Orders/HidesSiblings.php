<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\Collection;
use Tests\Architecture\Fixtures\Shop\Billing\Invoice;

/**
 * Known limit: PHPArkitect records neither a static property nor a type inside a generic, so no rule can report them.
 */
final class HidesSiblings
{
    /** @return Collection<int, Invoice> */
    public function invoices(): Collection
    {
        return new Collection(Invoice::$snakeAttributes);
    }
}
