<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\InvoiceDrafted;

final readonly class ListensToAnUnpublishedEvent
{
    public function handle(InvoiceDrafted $event): void {}
}
