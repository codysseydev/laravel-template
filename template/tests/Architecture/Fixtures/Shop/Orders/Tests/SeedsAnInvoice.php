<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\Invoice;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceFactory;

final class SeedsAnInvoice extends TestCase
{
    public function scenario(): mixed
    {
        InvoiceFactory::new()->create();

        return Invoice::query()->first();
    }
}
