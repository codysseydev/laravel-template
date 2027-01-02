<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\Stamp;

use Illuminate\Database\Eloquent\Factories\Factory;

/**
 * @extends Factory<Stamp>
 */
final class StampFactory extends Factory
{
    protected $model = Stamp::class;

    /**
     * @return array<string, string>
     */
    #[\Override]
    public function definition(): array
    {
        return ['motif' => 'lighthouse'];
    }
}
