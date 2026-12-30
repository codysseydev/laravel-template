<?php

declare(strict_types=1);

namespace Tests\Architecture;

use Arkitect\Analyzer\ClassDependency;
use Arkitect\Analyzer\ClassDescription;
use Arkitect\Expression\Description;
use Arkitect\Expression\Expression;
use Arkitect\Rules\Violation;
use Arkitect\Rules\ViolationMessage;
use Arkitect\Rules\Violations;
use Illuminate\Database\Eloquent\Factories\Attributes\UseModel;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Support\ServiceProvider;
use ReflectionClass;
use Throwable;

/**
 * A class may name a class of a sibling module only through the role it plays:
 *
 * - an implementer: the sibling's interface, and the types and exceptions in its method signatures,
 * - a listener: the sibling's published event that it handles,
 * - a service provider: the interface it binds to, or the published event it registers for, a class of its own module,
 * - a test: the sibling's factories and the models they make, the published events its module handles, and what a fake
 *   of an interface needs when its module implements that interface.
 *
 * A model or an enum of a sibling is never shared, except the model of a factory in a test. A class that cannot be
 * loaded has no role, so its imports stay banned.
 */
final readonly class SiblingImportsFollowRole implements Expression
{
    public function __construct(
        private Module $module,
        private ContractSignature $signature = new ContractSignature,
    ) {}

    public function describe(ClassDescription $theClass, string $because): Description
    {
        return new Description('should depend on a sibling module only as docs/ARCHITECTURE.md allows', $because);
    }

    public function evaluate(ClassDescription $theClass, Violations $violations, string $because): void
    {
        $names = array_map(static fn (ClassDependency $dependency): string => $dependency->getFQCN()->toString(), $theClass->getDependencies());

        foreach ($theClass->getDependencies() as $dependency) {
            $sibling = $dependency->getFQCN()->toString();

            if (! $this->module->isSibling($sibling) || $this->isAllowed($theClass->getFQCN(), $sibling, $names)) {
                continue;
            }

            $violations->add(Violation::createWithErrorLine(
                $theClass->getFQCN(),
                ViolationMessage::withDescription($this->describe($theClass, $because), 'depends on '.$sibling),
                $dependency->getLine(),
                $theClass->getFilePath(),
            ));
        }
    }

    /**
     * @param  list<string>  $names  every class that $class names
     */
    private function isAllowed(string $class, string $sibling, array $names): bool
    {
        try {
            $isTest = ClassRole::isTest($class);

            if ($isTest && $this->isFactoryOrItsModel($sibling, $names)) {
                return true;
            }

            if (! $this->isShareable($sibling)) {
                return false;
            }

            return match (true) {
                $isTest => $this->module->handlesInProduction($sibling) || $this->isNeededByAFake($class, $sibling),
                is_a($class, ServiceProvider::class, true) => $this->isWiredByProvider($class, $sibling),
                default => in_array($sibling, ClassRole::eventsHandledBy($class), true)
                    || $this->isNamedByAContract($sibling, ClassRole::contractsOf($class)),
            };
        } catch (Throwable) {
            return false;
        }
    }

    private function isShareable(string $sibling): bool
    {
        return ! enum_exists($sibling) && ! is_a($sibling, Model::class, true);
    }

    /**
     * @param  list<string>  $names
     */
    private function isFactoryOrItsModel(string $sibling, array $names): bool
    {
        return is_a($sibling, Factory::class, true) || array_any(
            $names,
            fn (string $name): bool => $this->module->isSibling($name)
                && is_a($name, Factory::class, true)
                && $this->modelOf($name) === $sibling,
        );
    }

    /**
     * Read without creating the factory: Factory::modelName() falls back to a guess in App\ when neither is declared.
     *
     * @param  class-string  $factory
     */
    private function modelOf(string $factory): ?string
    {
        $class = new ReflectionClass($factory);
        $attribute = $class->getAttributes(UseModel::class)[0] ?? null;
        $model = $attribute === null ? $class->getProperty('model')->getDefaultValue() : $attribute->newInstance()->class;

        return is_string($model) ? ltrim($model, '\\') : null;
    }

    /**
     * @param  class-string  $class
     */
    private function isNeededByAFake(string $class, string $sibling): bool
    {
        return $this->isNamedByAContract(
            $sibling,
            array_values(array_filter(ClassRole::contractsWithAnonymousClasses($class), $this->module->implementsInProduction(...))),
        );
    }

    /**
     * @param  list<string>  $contracts
     */
    private function isNamedByAContract(string $sibling, array $contracts): bool
    {
        return array_any(
            $contracts,
            fn (string $contract): bool => $this->module->isSibling($contract)
                && ($contract === $sibling || in_array($sibling, $this->signature->typesOf($contract), true)),
        );
    }

    /**
     * @param  class-string  $provider
     */
    private function isWiredByProvider(string $provider, string $sibling): bool
    {
        return array_any(
            ProviderWiring::partnersOf($sibling, $provider),
            fn (string $partner): bool => $this->module->owns($partner)
                && in_array($sibling, [...ClassRole::contractsOf($partner), ...ClassRole::eventsHandledBy($partner)], true),
        );
    }
}
