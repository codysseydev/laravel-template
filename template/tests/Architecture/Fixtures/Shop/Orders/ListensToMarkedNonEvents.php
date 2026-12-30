<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\MarkedEnum;
use Tests\Architecture\Fixtures\Shop\Billing\MarkedInterface;
use Tests\Architecture\Fixtures\Shop\Billing\MarkedModel;

/**
 * The marker makes a class an event, not a model, an enum or an interface.
 */
final readonly class ListensToMarkedNonEvents
{
    public function handle(MarkedModel|MarkedEnum|MarkedInterface $event): void {}
}
