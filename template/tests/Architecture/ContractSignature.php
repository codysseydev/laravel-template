<?php

declare(strict_types=1);

namespace Tests\Architecture;

use PhpParser\Node\Name;
use PhpParser\Node\Name\FullyQualified;
use PHPStan\PhpDocParser\Ast\AbstractNodeVisitor;
use PHPStan\PhpDocParser\Ast\Node as DocNode;
use PHPStan\PhpDocParser\Ast\NodeTraverser as DocTraverser;
use PHPStan\PhpDocParser\Ast\Type\IdentifierTypeNode;
use PHPStan\PhpDocParser\Lexer\Lexer;
use PHPStan\PhpDocParser\Parser\ConstExprParser;
use PHPStan\PhpDocParser\Parser\PhpDocParser;
use PHPStan\PhpDocParser\Parser\TokenIterator;
use PHPStan\PhpDocParser\Parser\TypeParser;
use PHPStan\PhpDocParser\ParserConfig;

/**
 * The classes named in an interface's own method signatures: native types, and the types in @param, @return and @throws,
 * because `array` or `Collection` alone does not say what they hold. A parent interface is a contract of its own.
 */
final class ContractSignature
{
    /**
     * @var array<string, list<string>>
     */
    private array $types = [];

    /**
     * @param  class-string  $contract
     * @return list<string>
     */
    public function typesOf(string $contract): array
    {
        return $this->types[$contract] ??= $this->read($contract);
    }

    /**
     * @param  class-string  $contract
     * @return list<string>
     */
    private function read(string $contract): array
    {
        [$declaration, $names] = SourceFile::declarationOf($contract);
        $types = [];

        foreach ($declaration->getMethods() as $method) {
            $native = array_values(array_filter([$method->returnType, ...array_column($method->params, 'type')]));
            $types = [...$types, ...SourceFile::classNamesIn($native)];

            foreach ($this->docTypesIn($method->getDocComment()?->getText() ?? '') as $name) {
                $resolved = str_starts_with($name, '\\') ? new FullyQualified(substr($name, 1)) : new Name($name);
                $types[] = $names->getResolvedClassName($resolved)->toString();
            }
        }

        return $types;
    }

    /**
     * @return list<string>
     */
    private function docTypesIn(string $docblock): array
    {
        if ($docblock === '') {
            return [];
        }

        $config = new ParserConfig([]);
        $constants = new ConstExprParser($config);
        $doc = new PhpDocParser($config, new TypeParser($config, $constants), $constants)
            ->parse(new TokenIterator(new Lexer($config)->tokenize($docblock)));

        $visitor = new class extends AbstractNodeVisitor
        {
            /** @var list<string> */
            public array $types = [];

            public function enterNode(DocNode $node): null
            {
                if ($node instanceof IdentifierTypeNode) {
                    $this->types[] = $node->name;
                }

                return null;
            }
        };

        new DocTraverser([$visitor])->traverse([
            ...array_column($doc->getParamTagValues(), 'type'),
            ...array_column($doc->getReturnTagValues(), 'type'),
            ...array_column($doc->getThrowsTagValues(), 'type'),
        ]);

        return $visitor->types;
    }
}
