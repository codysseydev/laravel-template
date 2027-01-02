<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet;

use Illuminate\Contracts\Bus\Dispatcher;

final readonly class GetStampSheetController
{
    public function __construct(private Dispatcher $dispatcher) {}

    public function __invoke(): StampSheetResource
    {
        $sheet = $this->dispatcher->dispatch(new GetStampSheetQuery);

        return new StampSheetResource($sheet);
    }
}
