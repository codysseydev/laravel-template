<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Stamps\GetStampSheet;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

final readonly class LabelStamps
{
    /**
     * @param  Closure(Request): Response  $next
     */
    public function handle(Request $request, Closure $next): Response
    {
        $response = $next($request);
        $response->headers->set('X-Stamps', 'sheet');

        return $response;
    }
}
