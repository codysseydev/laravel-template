<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps;

use {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet\GetStampSheetQuery;
use {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet\GetStampSheetQueryHandler;
use Illuminate\Support\Facades\Bus;
use Illuminate\Support\ServiceProvider;

final class StampsServiceProvider extends ServiceProvider
{
    public function boot(): void
    {
        $this->loadMigrationsFrom(__DIR__.'/Migrations');
        $this->loadRoutesFrom(__DIR__.'/stamps-routes.php');

        Bus::map([
            GetStampSheetQuery::class => GetStampSheetQueryHandler::class,
        ]);
    }
}
