<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\OrderCount;

final class FakesThroughAParent extends TestCase
{
    public function scenario(): mixed
    {
        return new readonly class extends FakeOrderCount
        {
            public function count(): OrderCount
            {
                return new OrderCount(2);
            }
        };
    }
}
