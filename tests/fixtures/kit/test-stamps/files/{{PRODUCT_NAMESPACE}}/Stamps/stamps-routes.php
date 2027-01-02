<?php

declare(strict_types=1);

use {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet\GetStampSheetController;
use Illuminate\Support\Facades\Route;

Route::middleware('api')->prefix('api')->group(function (): void {
    Route::get('/stamps', GetStampSheetController::class)->middleware('stamps.label')->name('stamps.sheet.show');
});
