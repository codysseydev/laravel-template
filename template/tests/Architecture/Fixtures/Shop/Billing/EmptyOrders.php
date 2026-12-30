<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

final readonly class EmptyOrders implements ReadsOrderCount
{
    public function count(): OrderCount
    {
        return new OrderCount(0);
    }
}
