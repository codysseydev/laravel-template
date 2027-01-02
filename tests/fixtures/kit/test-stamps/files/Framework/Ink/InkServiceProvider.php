<?php

declare(strict_types=1);

namespace Framework\Ink;

use Illuminate\Support\ServiceProvider;

final class InkServiceProvider extends ServiceProvider
{
    #[\Override]
    public function register(): void
    {
        // Read when the ink is used, because Composer starts the application before there is an .env file.
        $this->app->singleton(Ink::class, static fn (): Ink => new Ink(config()->string('services.stamps.ink')));
    }
}
