<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing\Exports;

final readonly class OrderTag
{
    public function __construct(public int $value) {}
}
