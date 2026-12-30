<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\PlaceOrder\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\Payment;
use Tests\Architecture\Fixtures\Shop\Billing\PaymentFactory;

final class SeedsAPayment extends TestCase
{
    public function scenario(): mixed
    {
        $payment = PaymentFactory::new()->create();

        return $payment instanceof Payment;
    }
}
