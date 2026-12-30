<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

final readonly class OrderCount
{
    public function __construct(public int $value) {}
}
