<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\Currency;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceLockedException;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsStock;

/**
 * Currency is a type of the class that shares a file with ReadsOrders, not of ReadsOrders.
 */
final class MocksAnUnimplementedContract extends TestCase
{
    public function scenario(): void
    {
        $this->expectException(InvoiceLockedException::class);
        $this->createMock(ReadsStock::class)->method('inStock')->willReturn(new Currency(1)->value > 0);
    }
}
