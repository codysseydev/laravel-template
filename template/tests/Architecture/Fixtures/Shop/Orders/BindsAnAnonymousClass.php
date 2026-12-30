<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\ServiceProvider;
use Tests\Architecture\Fixtures\Shop\Billing\OrderCount;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrderCount;

/**
 * Production code gives the implementation a name. Only a test may fake an interface with an anonymous class.
 */
final class BindsAnAnonymousClass extends ServiceProvider
{
    public function register(): void
    {
        $this->app->bind(ReadsOrderCount::class, static fn (): object => new class implements ReadsOrderCount
        {
            public function count(): OrderCount
            {
                return new OrderCount(1);
            }
        });
    }
}
