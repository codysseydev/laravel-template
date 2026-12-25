<?php

declare(strict_types=1);

namespace Framework\Cors\Tests;

use Framework\Cors\CorsServiceProvider;
use Illuminate\Contracts\Http\Kernel;
use Illuminate\Http\Request;
use InvalidArgumentException;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\Attributes\Test;
use Tests\TestCase;

final class CorsServiceProviderTest extends TestCase
{
    /**
     * @return array<string, array{string}>
     */
    public static function rejectedFrontendUrls(): array
    {
        return [
            'wildcard' => ['*'],
            'wildcard pattern' => ['https://*.example.com'],
            'trailing slash' => ['http://localhost:3000/'],
            'path' => ['http://localhost:3000/path'],
            'no scheme' => ['localhost:3000'],
            'other scheme' => ['ftp://x'],
            'list' => ['a,b'],
            'list of origins' => ['http://a.example,http://b.example'],
            'space inside' => ['http://a b'],
            'bad host' => ['http://-bad.example'],
            'port too long' => ['http://localhost:300000'],
        ];
    }

    #[Test]
    #[DataProvider('rejectedFrontendUrls')]
    public function it_stops_the_app_at_boot_for_a_frontend_url_that_is_not_one_origin(string $value): void
    {
        config(['cors.allowed_origins' => [$value]]);

        try {
            (new CorsServiceProvider($this->app))->boot();
        } catch (InvalidArgumentException $invalidArgumentException) {
            self::assertStringContainsString('FRONTEND_URL must be one exact origin such as "http://localhost:3000"', $invalidArgumentException->getMessage());
            self::assertStringContainsString('Got "'.$value.'"', $invalidArgumentException->getMessage());

            return;
        }

        self::fail('FRONTEND_URL='.$value.' was accepted.');
    }

    #[Test]
    public function it_accepts_one_exact_origin(): void
    {
        foreach (['http://localhost:3000', 'https://app.example.com', 'https://my--app.example.com', 'https://xn--bcher-kva.example', 'http://[::1]:3000'] as $value) {
            config(['cors.allowed_origins' => [$value]]);

            (new CorsServiceProvider($this->app))->boot();
        }

        $this->addToAssertionCount(1);
    }

    #[Test]
    public function it_does_nothing_when_no_origin_is_configured(): void
    {
        config(['cors.allowed_origins' => []]);

        (new CorsServiceProvider($this->app))->boot();

        $this->addToAssertionCount(1);
    }

    #[Test]
    public function it_renders_the_error_in_a_request_when_frontend_url_is_bad(): void
    {
        $names = ['FRONTEND_URL' => 'http://localhost:3200/', 'APP_DEBUG' => 'true', 'LOG_CHANNEL' => 'null'];
        $saved = [];

        foreach ($names as $name => $value) {
            $saved[$name] = [$_ENV[$name] ?? null, $_SERVER[$name] ?? null, getenv($name)];
            $_ENV[$name] = $_SERVER[$name] = $value;
            putenv($name.'='.$value);
        }

        try {
            $app = require base_path('bootstrap/app.php');
            $response = $app->make(Kernel::class)->handle(Request::create('/api/health/status', server: ['HTTP_ACCEPT' => 'application/json']));
        } finally {
            foreach ($saved as $name => [$env, $server, $process]) {
                unset($_ENV[$name], $_SERVER[$name]);

                if ($env !== null) {
                    $_ENV[$name] = $env;
                }

                if ($server !== null) {
                    $_SERVER[$name] = $server;
                }

                putenv($process === false ? $name : $name.'='.$process);
            }
        }

        self::assertSame(500, $response->getStatusCode());
        self::assertStringContainsString('FRONTEND_URL must be one exact origin', (string) $response->getContent());
    }
}
