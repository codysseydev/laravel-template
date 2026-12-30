<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\OrderTotal;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

final readonly class UsesTheContract
{
    public function __construct(public ReadsOrders $orders, public OrderTotal $total) {}
}
