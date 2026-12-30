<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Orders\Tests;

use PHPUnit\Framework\TestCase;
use Tests\Architecture\Fixtures\Shop\Billing\CreditNote;
use Tests\Architecture\Fixtures\Shop\Billing\MisdocumentedFactory;

final class SeedsWithAMisdocumentedFactory extends TestCase
{
    public function scenario(): mixed
    {
        return MisdocumentedFactory::new()->create() instanceof CreditNote;
    }
}
