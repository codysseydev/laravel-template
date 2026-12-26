<?php

declare(strict_types=1);

use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Http\Request;

$product = require __DIR__.'/../modules.php';

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        commands: __DIR__.'/../routes/console.php',
        health: '/up',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        //
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        $exceptions->shouldRenderJsonWhen(
            fn (Request $request): bool => $request->is('api/*') || $request->expectsJson(),
        );
    })
    ->create()
    // Laravel finds the root namespace through the app path. The product has no app/ folder, so
    // the app path is the namespace folder. Without it route:list and make:* throw "Unable to
    // detect application namespace".
    ->useAppPath(dirname(__DIR__).'/'.$product['namespace']);
