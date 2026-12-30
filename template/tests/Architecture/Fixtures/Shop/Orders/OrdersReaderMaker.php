<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

final class OrdersReaderMaker
{
    public static function make(): OrdersReader
    {
        return new OrdersReader;
    }
}
