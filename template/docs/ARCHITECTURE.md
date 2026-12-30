# {{PRODUCT_NAME}} Architecture

{{PRODUCT_PITCH}}

The product's decisions, glossary, brief and event model live in the `{{PRODUCT_SLUG}}-docs` brain vault. This file covers only how the code is laid out.

## Layout

```
{{PRODUCT_NAMESPACE}}/
  <Module>/          one bounded context per module
Framework/           shared infrastructure, no product rules
tests/Architecture/  architecture tests (module isolation, class shape, naming)
tests/Feature/       tests that run two modules together
database/            seeders and shared database config; migrations live in each module
routes/              route bootstrap only; each module owns its route file
```

There is no `app/` folder. A module's namespace is `{{PRODUCT_NAMESPACE}}\<Module>` and mirrors its directory path. `bootstrap/app.php` sets Laravel's app path to the `{{PRODUCT_NAMESPACE}}/` folder, because Laravel finds the root namespace as the `composer.json` PSR-4 entry whose path is the app path. Without it `php artisan route:list`, Blade components and mail fail with "Unable to detect application namespace".

## Modules

A module is a bounded context. It owns its models, migrations, slices and tests. Another module reaches it only through contracts and domain events, never through its classes, relationships or tables (`.ai/rules/isolation.md`).

The module list is the single file that registers every module. Add a new module there with `/new-module`.

## Slices

One action is one folder holding every piece it needs:

```
{{PRODUCT_NAMESPACE}}/<Module>/<Action>/
  <Action>Command.php          write slices; read slices use <Action>Query.php
  <Action>CommandHandler.php   orchestrates, holds no business logic
  <Action>Controller.php       single-action __invoke()
  <Action>Request.php          validation rules
  <Action>Resource.php         response shape
  <Action>Event.php            past-tense fact, only when state changes
  Tests/                       tests live beside the code
```

Models, factories, enums and exceptions sit in entity concept folders (`<Module>/<Entity>/`), never in type folders such as `Models/` or `Enums/`. The module's service provider maps each command to its handler with `Bus::map()` and loads its routes and migrations.

## Gates

The checks every change must pass are listed in `.factory/recipe.yml`, and they run in Docker. Run them with `/preflight`.

## Local development with a frontend

Run the frontend on `http://localhost:3000` and the API on `http://localhost:8000`. Both are on the site `localhost`, so `SameSite=Lax` cookies are sent and the frontend can read a host-only `XSRF-TOKEN` cookie. The template sets no session or CSRF cookie yet; this pairing is what cookie auth needs once a product adds it. `config/cors.php` allows the one origin in `FRONTEND_URL` (`.env.example`) with credentials; set it to one exact origin (`http(s)://host[:port]`, no path, no trailing slash, never `*`). Any other value stops the app at boot (`Framework\Cors\CorsServiceProvider`) with an error that names `FRONTEND_URL`, for web requests and for `artisan` alike, so fix the value first; an empty value allows nothing and does not fail. Open the browser at `localhost`, not `127.0.0.1`.

Traefik routes `{{PRODUCT_SLUG}}.test` and `localhost` to the app. The router is `laravel-{{PRODUCT_SLUG}}`, and the dev Traefik reads only containers labelled `product.slug={{PRODUCT_SLUG}}`. A Traefik without that constraint on the same Docker daemon also registers this router and can claim the `localhost` rule, and host port 8000 is published by one stack at a time.

The development ports of MySQL (`FORWARD_DB_PORT`, default 3306), Redis (`FORWARD_REDIS_PORT`, default 6379) and Mailpit (8025) are bound to `127.0.0.1` in `docker-compose.dev.yml`, so they answer only on the developer's own machine. Set only a port number in the two `FORWARD_*` variables, not an address. To open one on purpose, remove the `127.0.0.1:` prefix from its line in that file. The app on port 8000 is published on every interface and answers in the whole network for the hosts `{{PRODUCT_SLUG}}.test` and `localhost`, with detailed error pages on (`APP_DEBUG=true` in `.env.example`).
