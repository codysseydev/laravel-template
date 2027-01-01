<?php

declare(strict_types=1);

use Illuminate\Support\Facades\Route;

Route::middleware('api')->prefix('api')->group(function (): void {
    Route::get('/tags', static fn (): array => ['data' => []])->name('tags.tag.index');
});
