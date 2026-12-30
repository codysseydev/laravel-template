<?php

declare(strict_types=1);

namespace Tests\Architecture;

use Arkitect\Analyzer\ClassDescription;
use Arkitect\Analyzer\FileParserFactory;
use Arkitect\ClassSet;
use Arkitect\CLI\TargetPhpVersion;
use Throwable;

/**
 * One module, its siblings, and what its production classes implement and handle. The folder is read once, when a test
 * first needs the answer.
 */
final class Module
{
    /**
     * @var array{contracts: list<string>, events: list<string>}|null
     */
    private ?array $production = null;

    /**
     * @param  list<string>  $siblingNamespaces
     */
    public function __construct(
        private readonly string $namespace,
        private readonly string $folder,
        private readonly array $siblingNamespaces,
    ) {}

    public function owns(string $class): bool
    {
        return str_starts_with($class, $this->namespace.'\\');
    }

    public function isSibling(string $class): bool
    {
        return array_any($this->siblingNamespaces, static fn (string $namespace): bool => str_starts_with($class, $namespace.'\\'));
    }

    /**
     * @return list<string>
     */
    public function contractsInProduction(): array
    {
        return $this->production()['contracts'];
    }

    public function handlesInProduction(string $event): bool
    {
        return in_array($event, $this->production()['events'], true);
    }

    /**
     * @return array{contracts: list<string>, events: list<string>}
     */
    private function production(): array
    {
        return $this->production ??= $this->readProduction();
    }

    /**
     * @return array{contracts: list<string>, events: list<string>}
     */
    private function readProduction(): array
    {
        $parser = FileParserFactory::createFileParser(TargetPhpVersion::latest());
        $contracts = [];
        $events = [];

        foreach (ClassSet::fromDir($this->folder) as $file) {
            /** @var ClassDescription $class */
            foreach ($parser->parse($file->getContents(), $file->getRelativePathname())->classDescriptions() as $class) {
                try {
                    if (ClassRole::isTest($class->getFQCN())) {
                        continue;
                    }

                    $contracts = [...$contracts, ...ClassRole::contractsOf($class->getFQCN())];
                    $events = [...$events, ...ClassRole::eventsHandledBy($class->getFQCN())];
                } catch (Throwable) {
                    // A class that cannot be loaded has no role.
                }
            }
        }

        return ['contracts' => $contracts, 'events' => $events];
    }
}
