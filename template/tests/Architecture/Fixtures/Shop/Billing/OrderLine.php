<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

final readonly class OrderLine
{
    public function __construct(public int $value) {}
}
