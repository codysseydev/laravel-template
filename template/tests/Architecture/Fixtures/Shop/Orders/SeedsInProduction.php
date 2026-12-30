<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\InvoiceFactory;

final class SeedsInProduction
{
    public function run(): mixed
    {
        return InvoiceFactory::new()->create();
    }
}
