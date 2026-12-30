<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

interface ReadsOrderCount
{
    public function count(): OrderCount;
}
