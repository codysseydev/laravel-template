<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Polls;

use Illuminate\Support\ServiceProvider;

final class PollsServiceProvider extends ServiceProvider
{
    public function boot(): void
    {
        $this->loadRoutesFrom(__DIR__.'/polls-routes.php');
    }
}
