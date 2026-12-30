<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;

/**
 * Known limit: the check does not follow a loop. Write the call out.
 */
final class BindsInALoop extends ServiceProvider
{
    private const array CONTRACTS = [ReadsOrders::class => OrdersReader::class];

    public function register(): void
    {
        foreach (self::CONTRACTS as $contract => $reader) {
            $this->app->bind($contract, $reader);
        }
    }
}
