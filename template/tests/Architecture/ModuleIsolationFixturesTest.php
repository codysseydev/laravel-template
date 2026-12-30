<?php

declare(strict_types=1);

namespace Tests\Architecture;

use Arkitect\Analyzer\FileParserFactory;
use Arkitect\Analyzer\ParsingErrors;
use Arkitect\ClassSet;
use Arkitect\ClassSetRules;
use Arkitect\CLI\Progress\VoidProgress;
use Arkitect\CLI\Runner;
use Arkitect\CLI\TargetPhpVersion;
use Arkitect\Rules\Violations;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\TestCase;

/**
 * Scans the classes in Fixtures/Shop. The module Orders names classes of the module Billing in every allowed and
 * banned way.
 */
final class ModuleIsolationFixturesTest extends TestCase
{
    private const string SHOP = 'Tests\Architecture\Fixtures\Shop';

    /**
     * Class => the sibling classes it must not name. A fixture that is not listed must be clean.
     *
     * @var array<string, list<string>>
     */
    private const array BANNED = [
        'Order\BindsTheReaderOfOrders' => ['Billing\ReadsOrders', 'Orders\OrdersReader'],
        'Orders\BindsAnAnonymousClass' => ['Billing\OrderCount', 'Billing\ReadsOrderCount'],
        'Orders\BindsAndNamesASignatureType' => ['Billing\OrderTotal'],
        'Orders\BindsBesideTheProvider' => ['Billing\ReadsOrders'],
        'Orders\BindsForOneConsumer' => ['Billing\ReadsOrders'],
        'Orders\BindsInALoop' => ['Billing\ReadsOrders'],
        'Orders\BindsOutsideAProvider' => ['Billing\ReadsOrders'],
        'Orders\BindsTheClassOfASibling' => ['Billing\EmptyOrders', 'Billing\ReadsOrderCount'],
        'Orders\BindsThroughAMaker' => ['Billing\ReadsOrders'],
        'Orders\CannotBeLoaded' => ['Billing\ReadsStock'],
        'Orders\CountsAndNamesMore' => ['Billing\Currency', 'Billing\InvoiceLockedException'],
        'Orders\CountsOrders' => ['Billing\Currency', 'Billing\ReadsOrderCount'],
        'Orders\DescribesAListener' => ['Billing\InvoicePaid'],
        'Orders\HidesItsHandle' => ['Billing\InvoicePaid'],
        'Orders\InvoiceOwnerReader' => ['Billing\Invoice', 'Billing\InvoiceStatus'],
        'Orders\ListensAndNamesMore' => ['Billing\Invoice', 'Billing\InvoiceVoided'],
        'Orders\ListensToAnUnpublishedEvent' => ['Billing\InvoiceDrafted'],
        'Orders\ListensToMarkedNonEvents' => ['Billing\MarkedEnum', 'Billing\MarkedInterface', 'Billing\MarkedModel'],
        'Orders\ListensWithAnotherMethod' => ['Billing\InvoicePaid'],
        'Orders\OnlyResolvesTheContract' => ['Billing\ReadsOrders'],
        'Orders\OrderCounter' => ['Billing\Currency'],
        'Orders\RegistersAClassThatDoesNotListen' => ['Billing\InvoicePaid'],
        'Orders\RegistersAClosure' => ['Billing\InvoicePaid'],
        'Orders\RegistersAnUnpublishedEvent' => ['Billing\InvoiceDrafted'],
        'Orders\SeedsInProduction' => ['Billing\InvoiceFactory'],
        'Orders\TakesTheEventSecond' => ['Billing\InvoicePaid'],
        'Orders\Tests\FakeInvoiceOwner' => ['Billing\Invoice', 'Billing\InvoiceStatus'],
        'Orders\Tests\HandlesAnEventItself' => ['Billing\InvoiceReopened'],
        'Orders\Tests\MocksAnUnimplementedContract' => ['Billing\Currency', 'Billing\InvoiceLockedException', 'Billing\ReadsStock'],
        'Orders\Tests\OwnInvoiceFactory' => ['Billing\Invoice'],
        'Orders\Tests\SeedsAndNamesMore' => ['Billing\InvoiceStatus', 'Billing\Payment'],
        'Orders\Tests\SeedsThroughTheModel' => ['Billing\Invoice'],
        'Orders\Tests\SeedsWithAMisdocumentedFactory' => ['Billing\CreditNote'],
        'Orders\UsesTheContract' => ['Billing\OrderTotal', 'Billing\ReadsOrders'],
        'Orders\UsesTheModel' => ['Billing\Invoice'],
    ];

    #[Test]
    public function it_bans_exactly_the_imports_that_no_role_allows(): void
    {
        self::assertSame(self::BANNED, $this->bannedImports());
    }

    #[Test]
    public function it_allows_every_import_from_a_shared_kernel(): void
    {
        self::assertSame(
            ['Order\BindsTheReaderOfOrders' => ['Orders\OrdersReader']],
            $this->bannedImports(sharedKernels: ['Billing']),
        );
    }

    /**
     * @param  list<string>  $sharedKernels
     * @return array<string, list<string>>
     */
    private function bannedImports(array $sharedKernels = []): array
    {
        $folder = __DIR__.'/Fixtures/Shop';
        $violations = new Violations;
        $parsingErrors = new ParsingErrors;

        new Runner()->check(
            ClassSetRules::create(
                ClassSet::fromDir($folder),
                ...ModuleIsolationRules::forModules(self::SHOP, $folder, ['Orders', 'Billing', 'Order'], $sharedKernels),
            ),
            new VoidProgress,
            FileParserFactory::createFileParser(TargetPhpVersion::latest()),
            $violations,
            $parsingErrors,
            false,
        );

        self::assertCount(0, $parsingErrors);

        $banned = [];

        foreach ($violations as $violation) {
            preg_match('/^depends on ([^,\s]+)/', $violation->getError(), $match);
            $banned[$this->short($violation->getFqcn())][] = $this->short($match[1]);
        }

        ksort($banned);

        return array_map(static function (array $names): array {
            $names = array_values(array_unique($names));
            sort($names);

            return $names;
        }, $banned);
    }

    private function short(string $class): string
    {
        return substr($class, strlen(self::SHOP) + 1);
    }
}
