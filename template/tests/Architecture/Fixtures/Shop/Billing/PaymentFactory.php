<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

use Illuminate\Database\Eloquent\Factories\Attributes\UseModel;
use Illuminate\Database\Eloquent\Factories\Factory;

/**
 * The attribute wins over $model, as in Laravel.
 *
 * @extends Factory<Payment>
 */
#[UseModel(Payment::class)]
final class PaymentFactory extends Factory
{
    protected $model = CreditNote::class;

    public function definition(): array
    {
        return [];
    }
}
