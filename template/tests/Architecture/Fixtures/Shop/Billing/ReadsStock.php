<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

/**
 * No class of Orders implements it.
 */
interface ReadsStock
{
    /** @throws InvoiceLockedException */
    public function inStock(int $productId): bool;
}
