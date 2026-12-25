<?php

declare(strict_types=1);

$frontendUrl = trim((string) env('FRONTEND_URL'));

return [

    /*
    |--------------------------------------------------------------------------
    | Cross-Origin Resource Sharing (CORS)
    |--------------------------------------------------------------------------
    |
    | A browser frontend on another origin calls this API with
    | fetch(url, {credentials: 'include'}). The browser rejects the response
    | unless Access-Control-Allow-Origin names that exact origin and
    | Access-Control-Allow-Credentials is true, so allowed_origins holds the one
    | origin in FRONTEND_URL: scheme, host and port, no path, no trailing slash
    | (http://localhost:3000).
    |
    | FRONTEND_URL is trimmed. Empty or unset means no frontend is configured:
    | the list is empty and no cross-origin caller is allowed. Any other value
    | is passed on unchanged and checked when the app boots, by
    | Framework\Cors\CorsServiceProvider, which throws unless it is one
    | http(s) origin. Config files load before the exception handler is
    | registered, so the check cannot live here. With credentials on, the CORS
    | library echoes any request origin for a "*" entry, so a wildcard must
    | never reach it.
    |
    */

    'paths' => ['api/*', 'sanctum/csrf-cookie'],

    'allowed_methods' => ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],

    'allowed_origins' => $frontendUrl === '' ? [] : [$frontendUrl],

    'allowed_origins_patterns' => [],

    'allowed_headers' => ['Accept', 'Content-Type', 'X-Requested-With', 'X-XSRF-TOKEN'],

    'exposed_headers' => [],

    'max_age' => 600,

    'supports_credentials' => true,

];
