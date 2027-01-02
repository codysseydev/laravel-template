<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Polls\Tests;

use PHPUnit\Framework\Attributes\Test;
use Tests\TestCase;

final class PollsRouteTest extends TestCase
{
    #[Test]
    public function it_answers_at_its_address_with_its_header(): void
    {
        $this->getJson('/api/polls')
            ->assertOk()
            ->assertExactJson(['data' => ['days' => 7]])
            ->assertHeader('X-Polls', 'open');
    }
}
