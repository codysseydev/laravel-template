<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet;

use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\JsonResource;

final class StampSheetResource extends JsonResource
{
    public function __construct(private readonly StampSheet $sheet)
    {
        parent::__construct($sheet);
    }

    /**
     * @return array<string, mixed>
     */
    #[\Override]
    public function toArray(Request $request): array
    {
        return [
            'ink' => $this->sheet->ink,
            'stamps' => $this->sheet->stamps,
        ];
    }
}
