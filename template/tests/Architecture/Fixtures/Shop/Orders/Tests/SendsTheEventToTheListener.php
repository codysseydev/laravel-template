<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\InvoicePaid;
use Tests\Architecture\Fixtures\Shop\Orders\MarksOrderPaid;

final class SendsTheEventToTheListener extends TestCase
{
    public function scenario(): mixed
    {
        new MarksOrderPaid()->handle(new InvoicePaid(1));

        return null;
    }
}
