<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use Tests\Architecture\Fixtures\Shop\Billing\InvoiceReopened;

/**
 * Only a production class can make an event one that the module handles.
 */
final class HandlesAnEventItself
{
    public function handle(InvoiceReopened $event): void {}
}
