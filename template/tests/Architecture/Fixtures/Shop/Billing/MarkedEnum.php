<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

use Framework\Events\PublishedEvent;

enum MarkedEnum implements PublishedEvent
{
    case Paid;
}
