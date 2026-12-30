<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\Currency;
use Tests\Architecture\Fixtures\Shop\Billing\OrderCount;

/**
 * Implements the interface of Billing through an interface of its own module. Only the first may name classes of Billing.
 */
final readonly class OrderCounter implements CountsOrders
{
    public function count(): OrderCount
    {
        return new OrderCount(1);
    }

    public function currency(): Currency
    {
        return new Currency(1);
    }
}
