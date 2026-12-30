<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Health\GetStatus;

use Illuminate\Database\ConnectionInterface;
use Illuminate\Database\QueryException;

final readonly class DatabaseConnectionProbe
{
    public function __construct(private ConnectionInterface $database) {}

    public function isReachable(): bool
    {
        try {
            $this->database->selectOne('select 1');
        } catch (QueryException) {
            // The database refused or lost the connection. Nothing is lost: the report says it is not reachable.
            return false;
        }

        return true;
    }
}
