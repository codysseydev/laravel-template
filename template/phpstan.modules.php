<?php

declare(strict_types=1);

/**
 * PHPStan reads the module list from modules.php, so a new module is analysed
 * with no edit to phpstan.neon.
 */
$product = require __DIR__.'/modules.php';

$paths = ['Framework/', 'tools/'];
$migrations = ['database/migrations'];

foreach ($product['modules'] as $module) {
    $paths[] = $product['namespace'].'/'.$module.'/';

    $migrationFolder = $product['namespace'].'/'.$module.'/Migrations';

    if (is_dir(__DIR__.'/'.$migrationFolder)) {
        $migrations[] = $migrationFolder;
    }
}

// Paths from a PHP config file are not resolved against this folder the way
// NEON paths are. A baseline only matches absolute paths, and PHPStan run from
// another directory cannot find relative ones.
$absolute = static fn (array $relative): array => array_map(static fn (string $path): string => __DIR__.'/'.$path, $relative);

return [
    'parameters' => [
        'paths' => $absolute($paths),
        'databaseMigrationsPath' => $absolute($migrations),
    ],
];
