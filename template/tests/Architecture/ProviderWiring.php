<?php

declare(strict_types=1);

namespace Tests\Architecture;

use PhpParser\Node;
use PhpParser\Node\Arg;
use PhpParser\Node\Expr\Array_;
use PhpParser\Node\Expr\MethodCall;
use PhpParser\Node\Expr\StaticCall;
use PhpParser\Node\Identifier;
use PhpParser\Node\PropertyItem;
use PhpParser\NodeFinder;

/**
 * Reads which classes a service provider binds to an interface or registers for an event: from the container and
 * dispatcher calls in its source, and from the arrays that Laravel reads.
 *
 * The receiver of a call has no type here, so any object's bind() or listen() counts.
 */
final class ProviderWiring
{
    private const array CALLS = ['bind', 'bindIf', 'singleton', 'singletonIf', 'scoped', 'scopedIf', 'instance', 'listen'];

    private const array PROPERTIES = ['bindings', 'singletons', 'listen'];

    /**
     * @param  class-string  $provider
     * @return list<string>
     */
    public static function partnersOf(string $target, string $provider): array
    {
        [$declaration] = SourceFile::declarationOf($provider);
        $partners = [];

        foreach (new NodeFinder()->find($declaration, static fn (Node $node): bool => true) as $node) {
            foreach (self::pairsIn($node) as [$left, $right]) {
                if (in_array($target, SourceFile::classNamesIn($left), true)) {
                    $partners = [...$partners, ...SourceFile::classNamesIn($right)];
                }
            }
        }

        return $partners;
    }

    /**
     * @return list<array{Node, Node}>
     */
    private static function pairsIn(Node $node): array
    {
        if (($node instanceof MethodCall || $node instanceof StaticCall)
            && $node->name instanceof Identifier
            && in_array($node->name->toString(), self::CALLS, true)) {
            [$left, $right] = [...$node->args, null, null];

            return $left instanceof Arg && $right instanceof Arg ? [[$left, $right]] : [];
        }

        if ($node instanceof PropertyItem && in_array($node->name->toString(), self::PROPERTIES, true) && $node->default instanceof Array_) {
            $pairs = [];

            foreach ($node->default->items as $item) {
                if ($item->key !== null) {
                    $pairs[] = [$item->key, $item->value];
                }
            }

            return $pairs;
        }

        return [];
    }
}
