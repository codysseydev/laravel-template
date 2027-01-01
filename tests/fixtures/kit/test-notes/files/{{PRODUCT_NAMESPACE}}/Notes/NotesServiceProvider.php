<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Notes;

use Illuminate\Support\ServiceProvider;

final class NotesServiceProvider extends ServiceProvider
{
    public function boot(): void
    {
        $this->loadRoutesFrom(__DIR__.'/notes-routes.php');
    }
}
