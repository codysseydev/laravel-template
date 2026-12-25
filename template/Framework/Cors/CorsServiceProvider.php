<?php

declare(strict_types=1);

namespace Framework\Cors;

use Illuminate\Support\ServiceProvider;
use InvalidArgumentException;

/**
 * Stops the app at boot when FRONTEND_URL is not one exact origin.
 *
 * config/cors.php only trims the value. The check runs here because config files
 * load before the exception handler is registered, so a throw there is never
 * rendered. With credentials on, the CORS library echoes any request origin for a
 * "*" entry, so a wildcard must never reach it. An empty list allows nothing.
 */
final class CorsServiceProvider extends ServiceProvider
{
    private const string ORIGIN_PATTERN = '#^https?://(?:[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?|\[[0-9a-f:]+\])(?::[0-9]{1,5})?$#i';

    public function boot(): void
    {
        $origins = config('cors.allowed_origins');

        foreach (is_array($origins) ? $origins : [] as $origin) {
            if (! is_string($origin) || preg_match(self::ORIGIN_PATTERN, $origin) !== 1) {
                throw new InvalidArgumentException(sprintf(
                    'FRONTEND_URL must be one exact origin such as "http://localhost:3000": a scheme, a host and an optional port, with no path, no trailing slash and no wildcard. Got "%s".',
                    is_string($origin) ? $origin : get_debug_type($origin),
                ));
            }
        }
    }
}
