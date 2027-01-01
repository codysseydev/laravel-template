<?php

declare(strict_types=1);

use Illuminate\Support\Facades\Route;

Route::middleware('api')->prefix('api')->group(function (): void {
    Route::get('/notes', static fn (): array => ['data' => []])->name('notes.note.index');
});
