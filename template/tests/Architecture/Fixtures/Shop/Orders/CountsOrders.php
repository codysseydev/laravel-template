<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\Currency;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;

interface CountsOrders extends ReadsOrderCount
{
    public function currency(): Currency;
}
