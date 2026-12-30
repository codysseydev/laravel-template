<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\Invoice;

final class SeedsThroughTheModel extends TestCase
{
    public function scenario(): mixed
    {
        return Invoice::factory()->create();
    }
}
