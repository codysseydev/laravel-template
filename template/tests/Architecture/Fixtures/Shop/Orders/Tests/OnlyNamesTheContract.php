<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use Illuminate\Container\Container;
use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final class OnlyNamesTheContract extends TestCase
{
    public function scenario(): mixed
    {
        return new Container()->make(ReadsOrders::class);
    }
}
