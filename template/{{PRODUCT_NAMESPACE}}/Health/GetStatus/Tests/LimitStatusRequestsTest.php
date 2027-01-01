<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Health\GetStatus\Tests;

use Carbon\CarbonImmutable;
use Illuminate\Cache\RateLimiter;
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\Log;
use PHPUnit\Framework\Attributes\Test;
use RedisException;
use Tests\TestCase;

final class LimitStatusRequestsTest extends TestCase
{
    #[Test]
    public function it_refuses_the_61st_request_of_a_minute_and_names_the_seconds_to_wait(): void
    {
        $this->freezeTime();
        $this->sendAllowedRequests();

        $response = $this->getJson(route('health.status.show'))->assertTooManyRequests();

        $seconds = (int) $response->headers->get('Retry-After');
        $this->assertGreaterThan(0, $seconds);
        $response->assertExactJson(['message' => "Too many requests. Try again in {$seconds} seconds."]);
    }

    #[Test]
    public function it_answers_again_after_the_seconds_it_names(): void
    {
        // The first request comes late in its second and the refusal on a whole one: the worst case for rounding.
        $start = CarbonImmutable::parse('2027-01-01 12:00:00.900');
        $this->travelTo($start);
        $this->sendAllowedRequests();

        $refusedAt = $start->startOfSecond()->addSeconds(10);
        $this->travelTo($refusedAt);
        $seconds = (int) $this->getJson(route('health.status.show'))
            ->assertTooManyRequests()
            ->headers->get('Retry-After');

        $this->travelTo($refusedAt->addSeconds($seconds));
        $this->getJson(route('health.status.show'))->assertOk();
    }

    #[Test]
    public function it_still_refuses_shortly_before_the_minute_ends(): void
    {
        $start = CarbonImmutable::parse('2027-01-01 12:00:00.900');
        $this->travelTo($start);
        $this->sendAllowedRequests();

        $this->travelTo($start->addMilliseconds(59_600));
        $this->getJson(route('health.status.show'))->assertTooManyRequests();
    }

    #[Test]
    public function it_never_refuses_a_monitor_that_asks_every_10_seconds(): void
    {
        $start = CarbonImmutable::parse('2027-01-01 12:00:00.900');

        // More requests than the limit, so a count that never starts again would be seen.
        for ($request = 0; $request < 70; $request++) {
            $this->travelTo($start->addSeconds($request * 10));
            $this->getJson(route('health.status.show'))->assertOk();
        }
    }

    #[Test]
    public function it_does_not_hold_back_another_network_address(): void
    {
        $this->freezeTime();
        $this->sendAllowedRequests();
        $this->getJson(route('health.status.show'))->assertTooManyRequests();

        $this->withServerVariables(['REMOTE_ADDR' => '198.51.100.7'])
            ->getJson(route('health.status.show'))
            ->assertOk();
    }

    #[Test]
    public function it_answers_without_a_limit_when_the_database_cache_does_not_answer(): void
    {
        config()->set('database.connections.unreachable', config()->array('database.connections.mysql'));
        config()->set('database.connections.unreachable.host', '127.0.0.1');
        config()->set('database.connections.unreachable.port', 1);
        config()->set('database.connections.unreachable.url', null);
        config()->set('database.connections.unreachable.unix_socket', '');
        config()->set('database.default', 'unreachable');
        config()->set('cache.stores.database.connection', 'unreachable');
        $this->useCacheStore('database');
        Log::spy();

        $this->getJson(route('health.status.show'))
            ->assertOk()
            ->assertJsonPath('data.database_reachable', false);

        Log::shouldHaveReceived('warning')
            ->withArgs(fn (string $message, array $context): bool => $context['exception'] instanceof QueryException)
            ->once();
    }

    #[Test]
    public function it_answers_without_a_limit_when_redis_does_not_answer(): void
    {
        config()->set('database.redis.cache.host', '127.0.0.1');
        config()->set('database.redis.cache.port', 1);
        config()->set('database.redis.cache.url', null);
        // The Redis manager keeps the configuration it was built with.
        $this->app?->forgetInstance('redis');
        $this->useCacheStore('redis');
        Log::spy();

        $this->getJson(route('health.status.show'))
            ->assertOk()
            ->assertJsonPath('data.database_reachable', true);

        Log::shouldHaveReceived('warning')
            ->withArgs(fn (string $message, array $context): bool => $context['exception'] instanceof RedisException)
            ->once();
    }

    private function sendAllowedRequests(): void
    {
        for ($request = 0; $request < 60; $request++) {
            $this->getJson(route('health.status.show'))->assertOk();
        }
    }

    private function useCacheStore(string $store): void
    {
        config()->set('cache.default', $store);
        // Both keep what they were built with, so changing the configuration alone leaves the array store in use.
        Cache::forgetDriver($store);
        $this->app?->forgetInstance(RateLimiter::class);
    }
}
