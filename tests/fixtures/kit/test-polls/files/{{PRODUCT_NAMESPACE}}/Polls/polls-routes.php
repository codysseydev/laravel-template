<?php

declare(strict_types=1);

use Illuminate\Support\Facades\Route;

Route::middleware('api')->prefix('api')->group(function (): void {
    Route::get('/polls', static fn (): array => ['data' => []])->name('polls.poll.index');
});
