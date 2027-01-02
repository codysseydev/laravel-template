<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\Stamp;

use Illuminate\Database\Eloquent\Attributes\UseFactory;
use Illuminate\Database\Eloquent\Concerns\HasUlids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;

#[UseFactory(StampFactory::class)]
final class Stamp extends Model
{
    /** @use HasFactory<StampFactory> */
    use HasFactory;

    use HasUlids;
}
