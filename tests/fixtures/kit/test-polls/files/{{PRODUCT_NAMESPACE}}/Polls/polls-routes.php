<?php

declare(strict_types=1);

use Illuminate\Support\Facades\Route;

Route::middleware(['api', 'polls.label'])->prefix('api')->group(function (): void {
    Route::get('/polls', static fn (): array => ['data' => ['days' => config()->integer('services.polls.days')]])->name('polls.poll.index');
});
