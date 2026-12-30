<?php

declare(strict_types=1);

namespace Framework\Providers\Tests;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

/**
 * A model on the framework's own cache table, so these tests add no table.
 */
final class CacheRow extends Model
{
    public $incrementing = false;

    public $timestamps = false;

    protected $table = 'cache';

    protected $primaryKey = 'key';

    protected $keyType = 'string';

    /**
     * @return HasMany<self, $this>
     */
    public function sameExpiration(): HasMany
    {
        return $this->hasMany(self::class, 'expiration', 'expiration');
    }
}
