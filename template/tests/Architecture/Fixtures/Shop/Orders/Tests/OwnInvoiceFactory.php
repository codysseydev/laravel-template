<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use Illuminate\Database\Eloquent\Factories\Factory;
use Tests\Architecture\Fixtures\Shop\Billing\Invoice;

/**
 * A factory allows its model only when the sibling ships it.
 */
final class OwnInvoiceFactory extends Factory
{
    protected $model = Invoice::class;

    public function definition(): array
    {
        return [];
    }

    public static function paid(): self
    {
        return OwnInvoiceFactory::new();
    }
}
