<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Tags;

use Illuminate\Support\ServiceProvider;

final class TagsServiceProvider extends ServiceProvider
{
    public function boot(): void
    {
        $this->loadRoutesFrom(__DIR__.'/tags-routes.php');
    }
}
