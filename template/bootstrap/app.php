<?php

declare(strict_types=1);

use {{PRODUCT_NAMESPACE}}\Health\GetStatus\LimitStatusRequests;
use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Http\Request;

$product = require __DIR__.'/../modules.php';

$app = Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        $middleware->alias(['health.limit' => LimitStatusRequests::class]);
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        $exceptions->shouldRenderJsonWhen(
            fn (Request $request): bool => $request->is('api/*') || $request->expectsJson(),
        );
    })
    ->withEvents(discover: false)
    ->create();

// Laravel finds the root namespace through the app path. The product has no app/ folder, so the
// app path is the namespace folder. Without it route:list, Blade components, markdown mail and
// the make:* commands throw "Unable to detect application namespace". Event discovery is off:
// with this app path Laravel would scan <Namespace>/Listeners, which a module can be named.
return $app->useAppPath($app->basePath($product['namespace']));
