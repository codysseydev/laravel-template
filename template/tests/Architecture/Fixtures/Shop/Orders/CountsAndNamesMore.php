<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\Currency;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceLockedException;
use Tests\Architecture\Fixtures\Shop\Billing\OrderCount;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;

final readonly class CountsAndNamesMore implements ReadsOrderCount
{
    public function count(): OrderCount
    {
        return new OrderCount(1);
    }

    public function currency(): Currency
    {
        throw new InvoiceLockedException;
    }
}
