<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\ReadsStock;

/**
 * The parent class does not exist, so PHP cannot load this class and it has no role.
 */
final class CannotBeLoaded extends MissingReader implements ReadsStock
{
    public function inStock(int $productId): bool
    {
        return true;
    }
}
