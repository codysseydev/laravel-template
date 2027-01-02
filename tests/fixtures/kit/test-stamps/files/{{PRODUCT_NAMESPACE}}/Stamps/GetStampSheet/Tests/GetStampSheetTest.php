<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet\Tests;

use {{PRODUCT_NAMESPACE}}\Stamps\Stamp\Stamp;
use Illuminate\Foundation\Testing\RefreshDatabase;
use PHPUnit\Framework\Attributes\Test;
use Tests\TestCase;

final class GetStampSheetTest extends TestCase
{
    use RefreshDatabase;

    #[Test]
    public function it_shows_the_ink_of_the_environment_and_counts_the_stamps(): void
    {
        Stamp::factory()->count(2)->create();

        $this->getJson(route('stamps.sheet.show'))
            ->assertOk()
            ->assertExactJson(['data' => ['ink' => 'green', 'stamps' => 2]])
            ->assertHeader('X-Stamps', 'sheet');
    }
}
