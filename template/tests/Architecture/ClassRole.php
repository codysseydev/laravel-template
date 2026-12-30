<?php

declare(strict_types=1);

namespace Tests\Architecture;

use Framework\Events\PublishedEvent;
use PHPUnit\Framework\TestCase;
use ReflectionIntersectionType;
use ReflectionMethod;
use ReflectionNamedType;
use ReflectionType;
use ReflectionUnionType;

/**
 * Reads from the autoloaded class what it does. PHP throws when a class cannot be loaded.
 */
final class ClassRole
{
    public static function isTest(string $class): bool
    {
        return str_contains($class, '\Tests\\') || is_a($class, TestCase::class, true);
    }

    /**
     * The interfaces a class implements. An interface that extends another one implements nothing.
     *
     * @return list<string>
     */
    public static function contractsOf(string $class): array
    {
        return class_exists($class) ? array_values(class_implements($class)) : [];
    }

    /**
     * The published events that a public handle() or __invoke() takes as its first parameter.
     *
     * @return list<string>
     */
    public static function eventsHandledBy(string $class): array
    {
        if (! class_exists($class)) {
            return [];
        }

        $events = [];

        foreach (['handle', '__invoke'] as $name) {
            if (! method_exists($class, $name)) {
                continue;
            }

            $method = new ReflectionMethod($class, $name);

            if ($method->isPublic()) {
                $events = [...$events, ...self::namesIn(($method->getParameters()[0] ?? null)?->getType())];
            }
        }

        return array_values(array_filter(
            $events,
            static fn (string $event): bool => class_exists($event) && is_a($event, PublishedEvent::class, true),
        ));
    }

    /**
     * @return list<string>
     */
    private static function namesIn(?ReflectionType $type): array
    {
        return match (true) {
            $type instanceof ReflectionNamedType => [$type->getName()],
            $type instanceof ReflectionUnionType, $type instanceof ReflectionIntersectionType => array_merge(...array_map(self::namesIn(...), $type->getTypes())),
            default => [],
        };
    }
}
