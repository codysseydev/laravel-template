<?php

declare(strict_types=1);

namespace Tests;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Foundation\Testing\TestCase as BaseTestCase;

abstract class TestCase extends BaseTestCase
{
    /**
     * The service provider sets strictness and unguards models in static
     * properties of Model. They are reset so that nothing carries over to a
     * test that does not start the application.
     */
    protected function tearDown(): void
    {
        try {
            parent::tearDown();
        } finally {
            Model::shouldBeStrict(false);
            Model::handleLazyLoadingViolationUsing(null);
            Model::reguard();
        }
    }
}
