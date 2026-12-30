<?php

declare(strict_types=1);

namespace Tests\Feature;

use PHPUnit\Framework\Attributes\Test;
use Tests\TestCase;

/**
 * Tests which run two modules together live in this folder. This one only keeps
 * the suite from being empty.
 */
final class ApplicationBootTest extends TestCase
{
    #[Test]
    public function it_runs_against_the_booted_application(): void
    {
        self::assertTrue($this->app->isBooted());
    }
}
