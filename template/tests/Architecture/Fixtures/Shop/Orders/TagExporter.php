<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders;

use Tests\Architecture\Fixtures\Shop\Billing\Exports\ExportsTags;
use Tests\Architecture\Fixtures\Shop\Billing\Exports\OrderTag as ExportedTag;
use Tests\Architecture\Fixtures\Shop\Billing\OrderTag;

final readonly class TagExporter implements ExportsTags
{
    public function export(array $tags): void
    {
        array_map(static fn (OrderTag|ExportedTag $tag): int => $tag->value, $tags);
    }
}
