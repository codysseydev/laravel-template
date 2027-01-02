<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet;

final readonly class StampSheet
{
    public function __construct(
        public string $ink,
        public int $stamps,
    ) {}
}
