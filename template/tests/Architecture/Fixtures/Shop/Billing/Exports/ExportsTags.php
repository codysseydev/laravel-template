<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing\Exports;

/**
 * Two classes with the same short name, so Pint keeps the leading backslash on one of them.
 */
interface ExportsTags
{
    /** @param list<OrderTag|\Tests\Architecture\Fixtures\Shop\Billing\OrderTag> $tags */
    public function export(array $tags): void;
}
