<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet;

use {{PRODUCT_NAMESPACE}}\Stamps\Stamp\Stamp;
use Framework\Ink\Ink;

final readonly class GetStampSheetQueryHandler
{
    public function __construct(private Ink $ink) {}

    public function handle(GetStampSheetQuery $query): StampSheet
    {
        return new StampSheet($this->ink->color, Stamp::query()->count());
    }
}
