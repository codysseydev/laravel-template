<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\PlaceOrder;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceFactory;

/**
 * Not in a Tests folder. It is a test because it extends TestCase.
 */
final class SeedsBesideTheSlice extends TestCase
{
    public function scenario(): mixed
    {
        return InvoiceFactory::new()->create();
    }
}
