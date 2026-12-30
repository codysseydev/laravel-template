<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

enum InvoiceStatus: string
{
    case Paid = 'paid';
}
