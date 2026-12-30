<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\OrderMissingException;
use Tests\Architecture\Fixtures\Shop\Billing\OrderTotal;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class MocksTheContract extends TestCase
{
    public function scenario(): void
    {
        $this->expectException(OrderMissingException::class);
        $this->createMock(ReadsOrders::class)->method('total')->willReturn(new OrderTotal(1));
    }
}
