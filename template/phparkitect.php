<?php

declare(strict_types=1);

use Arkitect\ClassSet;
use Arkitect\CLI\Config;
use Tests\Architecture\ClassShapeRules;
use Tests\Architecture\ExceptionRules;
use Tests\Architecture\FrameworkIsolationRules;
use Tests\Architecture\ModuleIsolationRules;
use Tests\Architecture\NamingRules;
use Tests\Architecture\ProductModules;

/**
 * Architecture rules enforced by PHPArkitect, run via `composer arkitect`.
 *
 * The module list comes from modules.php through ProductModules. The module
 * isolation rule also scans the test folders of the modules. The other rules
 * do not.
 */
return static function (Config $config): void {
    $appCode = ClassSet::fromDir(__DIR__.'/Framework', __DIR__.'/'.ProductModules::namespace())
        ->excludePath('*/Tests/*')
        ->excludePath('Tests/*');

    $config->add(
        ClassSet::fromDir(__DIR__.'/'.ProductModules::namespace()),
        ...ModuleIsolationRules::rules(),
    );

    $config->add(
        $appCode,
        ...FrameworkIsolationRules::rules(),
        ...ClassShapeRules::rules(),
        ...NamingRules::rules(),
        ...ExceptionRules::rules(),
        // The included file is generated. Do not edit it.
        ...require __DIR__.'/kanon-phparkitect.php',
    );
};
