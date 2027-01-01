<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Health\GetStatus;

use Closure;
use Illuminate\Cache\RateLimiter;
use Illuminate\Http\Exceptions\ThrottleRequestsException;
use Illuminate\Http\Request;
use Psr\Log\LoggerInterface;
use Symfony\Component\HttpFoundation\Response;
use Throwable;

/**
 * Limits the health check for each network address. Without a working cache it lets every request through,
 * so the address still reports on the database.
 */
final readonly class LimitStatusRequests
{
    private const int MAX_REQUESTS = 60;

    private const int WINDOW_SECONDS = 60;

    public function __construct(
        private RateLimiter $limiter,
        private LoggerInterface $logger,
    ) {}

    /**
     * @param  Closure(Request): Response  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        $seconds = $this->secondsToWait('health.status:'.$request->ip());

        if ($seconds !== null) {
            throw new ThrottleRequestsException(
                "Too many requests. Try again in {$seconds} seconds.",
                headers: ['Retry-After' => $seconds],
            );
        }

        return $next($request);
    }

    private function secondsToWait(string $key): ?int
    {
        try {
            if ($this->limiter->increment($key, self::WINDOW_SECONDS) <= self::MAX_REQUESTS) {
                return null;
            }

            // availableIn() counts in whole seconds, but the count can expire almost a second later.
            return $this->limiter->availableIn($key) + 1;
        } catch (Throwable $exception) {
            $this->logger->warning('The health check is not limited, because the cache does not answer.', [
                'exception' => $exception,
            ]);

            return null;
        }
    }
}
