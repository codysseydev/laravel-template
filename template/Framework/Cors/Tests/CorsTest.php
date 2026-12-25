<?php

declare(strict_types=1);

namespace Framework\Cors\Tests;

use PHPUnit\Framework\Attributes\Test;
use Tests\TestCase;

/**
 * phpunit.xml sets FRONTEND_URL to http://localhost:3999, which differs from the
 * value in .env.example, so these tests fail when the variable does not reach
 * config/cors.php.
 */
final class CorsTest extends TestCase
{
    private const string FRONTEND = 'http://localhost:3999';

    private const string FOREIGN = 'https://attacker.example';

    #[Test]
    public function it_reads_the_one_allowed_origin_from_frontend_url(): void
    {
        self::assertSame([self::FRONTEND], config('cors.allowed_origins'));
        self::assertTrue(config('cors.supports_credentials'));
    }

    #[Test]
    public function it_answers_the_frontend_origin_with_credentials_allowed(): void
    {
        $this->withHeaders(['Origin' => self::FRONTEND])
            ->getJson('/api/health/status')
            ->assertOk()
            ->assertHeader('Access-Control-Allow-Origin', self::FRONTEND)
            ->assertHeader('Access-Control-Allow-Credentials', 'true');
    }

    #[Test]
    public function it_answers_a_preflight_for_a_credentialed_post(): void
    {
        $response = $this->options('/api/health/status', [], [
            'Origin' => self::FRONTEND,
            'Access-Control-Request-Method' => 'POST',
            'Access-Control-Request-Headers' => 'content-type,x-xsrf-token',
        ]);

        $response->assertSuccessful()
            ->assertHeader('Access-Control-Allow-Origin', self::FRONTEND)
            ->assertHeader('Access-Control-Allow-Credentials', 'true')
            ->assertHeader('Access-Control-Max-Age', '600');
        self::assertStringContainsString('POST', (string) $response->headers->get('Access-Control-Allow-Methods'));
        self::assertStringContainsString('content-type', (string) $response->headers->get('Access-Control-Allow-Headers'));
        self::assertStringContainsString('x-xsrf-token', (string) $response->headers->get('Access-Control-Allow-Headers'));
    }

    #[Test]
    public function it_never_echoes_a_foreign_origin_or_a_wildcard(): void
    {
        $actual = $this->withHeaders(['Origin' => self::FOREIGN])->getJson('/api/health/status');
        $preflight = $this->options('/api/health/status', [], [
            'Origin' => self::FOREIGN,
            'Access-Control-Request-Method' => 'POST',
        ]);

        foreach ([$actual, $preflight] as $response) {
            self::assertSame(self::FRONTEND, $response->headers->get('Access-Control-Allow-Origin'));
        }
    }

    #[Test]
    public function it_adds_the_headers_to_an_error_response(): void
    {
        $this->withHeaders(['Origin' => self::FRONTEND])
            ->getJson('/api/does-not-exist')
            ->assertNotFound()
            ->assertHeader('Access-Control-Allow-Origin', self::FRONTEND)
            ->assertHeader('Access-Control-Allow-Credentials', 'true');
    }

    #[Test]
    public function it_allows_no_origin_when_frontend_url_is_unset(): void
    {
        config(['cors' => $this->corsConfigWithFrontendUrl(null)]);

        self::assertSame([], config('cors.allowed_origins'));

        $this->withHeaders(['Origin' => self::FRONTEND])
            ->getJson('/api/health/status')
            ->assertOk()
            ->assertHeaderMissing('Access-Control-Allow-Origin')
            ->assertHeaderMissing('Access-Control-Allow-Credentials');

        $this->options('/api/health/status', [], [
            'Origin' => self::FRONTEND,
            'Access-Control-Request-Method' => 'POST',
        ])->assertHeaderMissing('Access-Control-Allow-Origin');
    }

    #[Test]
    public function it_allows_no_origin_when_frontend_url_is_empty(): void
    {
        foreach (['', '   '] as $value) {
            self::assertSame([], $this->corsConfigWithFrontendUrl($value)['allowed_origins'], $value);
        }
    }

    #[Test]
    public function it_passes_the_trimmed_value_on_unchanged_for_the_boot_check(): void
    {
        self::assertSame([self::FRONTEND], $this->corsConfigWithFrontendUrl('  '.self::FRONTEND."\n")['allowed_origins']);
        self::assertSame(['*'], $this->corsConfigWithFrontendUrl('*')['allowed_origins']);
    }

    /**
     * @return array<string, mixed>
     */
    private function corsConfigWithFrontendUrl(?string $value): array
    {
        $env = $_ENV['FRONTEND_URL'] ?? null;
        $server = $_SERVER['FRONTEND_URL'] ?? null;
        $process = getenv('FRONTEND_URL');

        unset($_ENV['FRONTEND_URL'], $_SERVER['FRONTEND_URL']);
        putenv($value === null ? 'FRONTEND_URL' : 'FRONTEND_URL='.$value);

        if ($value !== null) {
            $_ENV['FRONTEND_URL'] = $value;
            $_SERVER['FRONTEND_URL'] = $value;
        }

        try {
            /** @var array<string, mixed> $config */
            $config = require base_path('config/cors.php');

            return $config;
        } finally {
            unset($_ENV['FRONTEND_URL'], $_SERVER['FRONTEND_URL']);

            if ($env !== null) {
                $_ENV['FRONTEND_URL'] = $env;
            }

            if ($server !== null) {
                $_SERVER['FRONTEND_URL'] = $server;
            }

            putenv($process === false ? 'FRONTEND_URL' : 'FRONTEND_URL='.$process);
        }
    }
}
