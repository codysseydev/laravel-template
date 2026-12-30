<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Illuminate\Support\Collection;
use Tests\Architecture\Fixtures\Shop\Billing\OrderCount;
use Tests\Architecture\Fixtures\Shop\Billing\OrderLine;
use Tests\Architecture\Fixtures\Shop\Billing\OrderMissingException;
use Tests\Architecture\Fixtures\Shop\Billing\OrderTag;
use Tests\Architecture\Fixtures\Shop\Billing\OrderTotal;
use Tests\Architecture\Fixtures\Shop\Billing\ReadsOrders;
use Tests\Architecture\Fixtures\Shop\Billing\Refund;

final readonly class OrdersReader implements ReadsOrders
{
    public function count(): OrderCount
    {
        return new OrderCount(1);
    }

    public function total(int $orderId): ?OrderTotal
    {
        return $orderId > 0 ? new OrderTotal($orderId) : throw new OrderMissingException;
    }

    public function change(Refund|int $change, array $tags): void
    {
        array_map(static fn (OrderTag $tag): int => $tag->value, $tags);
    }

    public function lines(int $orderId): Collection
    {
        return new Collection([new OrderLine($orderId)]);
    }
}
