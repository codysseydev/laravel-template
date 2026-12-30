<?php

declare(strict_types=1);

namespace Tests\Architecture;

use LogicException;
use PhpParser\NameContext;
use PhpParser\Node;
use PhpParser\Node\Name\FullyQualified;
use PhpParser\Node\Stmt\ClassLike;
use PhpParser\NodeFinder;
use PhpParser\NodeTraverser;
use PhpParser\NodeVisitor\NameResolver;
use PhpParser\NodeVisitorAbstract;
use PhpParser\ParserFactory;
use ReflectionClass;

/**
 * Reads a class from the file that declares it. ClassDescription::getFilePath() is relative to the scanned folder, so
 * the path comes from reflection.
 */
final class SourceFile
{
    /**
     * The declaration of this class only, because a file can declare more than one, and the namespace and `use`
     * statements that apply to it, to resolve the names in its docblocks.
     *
     * @param  class-string  $class
     * @return array{ClassLike, NameContext}
     */
    public static function declarationOf(string $class): array
    {
        $reflection = new ReflectionClass($class);
        $names = new NameResolver;
        $visitor = new class($reflection->getName(), $names->getNameContext()) extends NodeVisitorAbstract
        {
            /** @var array{ClassLike, NameContext}|null */
            public ?array $found = null;

            public function __construct(private readonly string $class, private readonly NameContext $names) {}

            public function enterNode(Node $node): null
            {
                if ($node instanceof ClassLike && $node->namespacedName?->toString() === $this->class) {
                    $this->found = [$node, clone $this->names];
                }

                return null;
            }
        };

        $code = (string) file_get_contents((string) $reflection->getFileName());
        new NodeTraverser($names, $visitor)->traverse(new ParserFactory()->createForHostVersion()->parse($code) ?? []);

        return $visitor->found ?? throw new LogicException($class.' is not declared in '.$reflection->getFileName());
    }

    /**
     * @param  Node|list<Node>  $nodes
     * @return list<string>
     */
    public static function classNamesIn(Node|array $nodes): array
    {
        return array_values(array_map(
            static fn (FullyQualified $name): string => $name->toString(),
            new NodeFinder()->findInstanceOf($nodes, FullyQualified::class),
        ));
    }
}
