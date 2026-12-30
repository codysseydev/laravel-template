<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

use Illuminate\Support\Collection;

interface ReadsOrders extends ReadsOrderCount
{
    /** @throws OrderMissingException */
    public function total(int $orderId): ?OrderTotal;

    /** @param list<OrderTag> $tags */
    public function change(Refund|int $change, array $tags): void;

    /** @return Collection<int, OrderLine> */
    public function lines(int $orderId): Collection;
}
