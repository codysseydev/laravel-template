<?php

declare(strict_types=1);

namespace Framework\Providers;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\Relation;
use Illuminate\Support\ServiceProvider;
use Psr\Log\LoggerInterface;

final class AppServiceProvider extends ServiceProvider
{
    public function boot(LoggerInterface $logger): void
    {
        Model::unguard();
        Model::shouldBeStrict();
        Relation::requireMorphMap();

        // A lazy load is a slow query, not a wrong result, so it must not fail a
        // user's request. Discarded and missing attributes can write or show
        // wrong data, so those still throw.
        if ($this->app->isProduction()) {
            Model::handleLazyLoadingViolationUsing(static function (Model $model, string $relation) use ($logger): void {
                $logger->warning('Lazy loading violation.', ['model' => $model::class, 'relation' => $relation]);
            });
        }
    }
}
