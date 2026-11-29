<?php

declare(strict_types=1);

namespace Tests\Architecture;

use FilesystemIterator;
use PHPUnit\Framework\Attributes\Test;
use PHPUnit\Framework\TestCase;
use RecursiveCallbackFilterIterator;
use RecursiveDirectoryIterator;
use RecursiveIteratorIterator;

/**
 * An action folder with a controller is a slice. A write slice keeps its command and handler even when the work
 * looks like infrastructure (see architecture.md, "Vertical slices"), and a read slice keeps its query handler.
 */
final class SliceCompletenessTest extends TestCase
{
    #[Test]
    public function it_gives_every_action_folder_with_a_controller_its_handler(): void
    {
        $modules = dirname(__DIR__, 2).'/'.ProductModules::namespace();

        self::assertSame([], $this->incompleteSlices($modules));
    }

    #[Test]
    public function it_reports_a_controller_folder_with_no_command_or_handler(): void
    {
        $root = $this->fixture(['Accounts/SignOut' => ['SignOutController.php', 'SignOutRequest.php']]);

        self::assertSame(
            ['Accounts/SignOut: has a controller but no (Command and CommandHandler) or QueryHandler'],
            $this->incompleteSlices($root),
        );
    }

    #[Test]
    public function it_reports_a_command_with_no_handler(): void
    {
        $root = $this->fixture(['Accounts/SignOut' => ['SignOutController.php', 'SignOutCommand.php']]);

        self::assertCount(1, $this->incompleteSlices($root));
    }

    #[Test]
    public function it_accepts_a_write_slice_and_a_read_slice(): void
    {
        $root = $this->fixture([
            'Accounts/SignOut' => ['SignOutController.php', 'SignOutCommand.php', 'SignOutCommandHandler.php'],
            'Accounts/GetCurrentAccount' => ['GetCurrentAccountController.php', 'GetCurrentAccountQueryHandler.php'],
        ]);

        self::assertSame([], $this->incompleteSlices($root));
    }

    #[Test]
    public function it_ignores_test_folders(): void
    {
        $root = $this->fixture(['Accounts/SignOut/Tests' => ['SignOutControllerTest.php']]);

        self::assertSame([], $this->incompleteSlices($root));
    }

    /**
     * @return list<string>
     */
    private function incompleteSlices(string $modulesRoot): array
    {
        $directories = new RecursiveIteratorIterator(new RecursiveCallbackFilterIterator(
            new RecursiveDirectoryIterator($modulesRoot, FilesystemIterator::SKIP_DOTS),
            static fn (\SplFileInfo $entry): bool => ! $entry->isDir() || $entry->getFilename() !== 'Tests',
        ), RecursiveIteratorIterator::SELF_FIRST);

        $problems = [];

        foreach ($directories as $entry) {
            if (! $entry->isDir() || glob($entry->getPathname().'/*Controller.php') === []) {
                continue;
            }

            $hasCommand = glob($entry->getPathname().'/*Command.php') !== [];
            $hasCommandHandler = glob($entry->getPathname().'/*CommandHandler.php') !== [];
            $hasQueryHandler = glob($entry->getPathname().'/*QueryHandler.php') !== [];

            if ((! $hasCommand || ! $hasCommandHandler) && ! $hasQueryHandler) {
                $problems[] = substr($entry->getPathname(), strlen($modulesRoot) + 1)
                    .': has a controller but no (Command and CommandHandler) or QueryHandler';
            }
        }

        sort($problems);

        return $problems;
    }

    /**
     * @param  array<string, list<string>>  $folders
     */
    private function fixture(array $folders): string
    {
        $root = sys_get_temp_dir().'/slice-completeness-'.bin2hex(random_bytes(6));

        foreach ($folders as $folder => $files) {
            mkdir($root.'/'.$folder, 0777, true);

            foreach ($files as $file) {
                touch($root.'/'.$folder.'/'.$file);
            }
        }

        return $root;
    }
}
