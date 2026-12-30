<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Database\Eloquent\Model;

/**
 * Makes an Invoice. The docblock and the return type of create() name another model.
 *
 * @extends Factory<CreditNote>
 */
final class MisdocumentedFactory extends Factory
{
    protected $model = Invoice::class;

    public function definition(): array
    {
        return [];
    }

    public function create($attributes = [], ?Model $parent = null): CreditNote
    {
        return new CreditNote;
    }
}
