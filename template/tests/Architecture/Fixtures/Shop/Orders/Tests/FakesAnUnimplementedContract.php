<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsStock;

final class FakesAnUnimplementedContract extends TestCase
{
    public function scenario(): mixed
    {
        return new class implements ReadsStock
        {
            public function inStock(int $productId): bool
            {
                return true;
            }
        };
    }
}
