<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use Tests\Architecture\Fixtures\Shop\Billing\OrderCount;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;

readonly class FakeOrderCount implements ReadsOrderCount
{
    public function count(): OrderCount
    {
        return new OrderCount(1);
    }
}
