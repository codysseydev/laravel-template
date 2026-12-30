<?php

declare(strict_types=1);

namespace Tests\Architecture;

use PhpParser\Node;
use PhpParser\Node\Name\FullyQualified;
use PhpParser\NodeFinder;
use PhpParser\NodeTraverser;
use PhpParser\NodeVisitor;
use PhpParser\NodeVisitor\NameResolver;
use PhpParser\ParserFactory;
use ReflectionClass;

/**
 * The syntax tree of the file that declares a class. ClassDescription::getFilePath() is relative to the scanned folder,
 * so the path comes from reflection.
 */
final class SourceFile
{
    /**
     * @param  class-string  $class
     * @param  list<NodeVisitor>  $visitors
     * @return list<Node>
     */
    public static function parse(string $class, NameResolver $names = new NameResolver, array $visitors = []): array
    {
        $code = (string) file_get_contents((string) new ReflectionClass($class)->getFileName());

        return array_values(new NodeTraverser($names, ...$visitors)->traverse(new ParserFactory()->createForHostVersion()->parse($code) ?? []));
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
