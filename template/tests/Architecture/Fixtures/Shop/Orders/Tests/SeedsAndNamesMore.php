<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceFactory;
use Tests\Architecture\Fixtures\Shop\Billing\InvoiceStatus;
use Tests\Architecture\Fixtures\Shop\Billing\Payment;

final class SeedsAndNamesMore extends TestCase
{
    public function scenario(): mixed
    {
        return InvoiceFactory::new()->create(['status' => InvoiceStatus::Paid, 'payment' => new Payment]);
    }
}
