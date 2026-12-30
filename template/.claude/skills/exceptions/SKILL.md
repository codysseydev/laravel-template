---
name: exceptions
description: >-
  Add a domain exception to a {{PRODUCT_NAME}} module: the module base exception,
  a specific exception with a named constructor, and the right HTTP status.
---

# Domain Exception Hierarchy

Exceptions render themselves, so controllers never need try-catch.

## Pattern

Each module has an abstract base exception that extends `DomainException` and
implements `render()`. Specific exceptions extend the base and override `render()`
when the status differs.

```
<Module>Exception (abstract, default 409)
  InvalidStateException (inherits 409)
  NotAuthorizedException (overrides to 403)
```

## Module base exception

Create it at the module root, next to the service provider:

```php
<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Orders;

use DomainException;
use Illuminate\Http\JsonResponse;

abstract class OrdersException extends DomainException
{
    public function render(): JsonResponse
    {
        return new JsonResponse(
            data: ['message' => $this->getMessage()],
            status: 409,
        );
    }
}
```

The default is 409 Conflict, which fits most state violations such as already
cancelled or duplicate purchase.

## Specific exceptions

Place each in the entity concept folder it relates to, and build it through a
named constructor:

```php
<?php

declare(strict_types=1);

namespace {{PRODUCT_NAMESPACE}}\Orders\Order;

use Illuminate\Http\JsonResponse;
use {{PRODUCT_NAMESPACE}}\Orders\OrdersException;

final class NotOrderOwnerException extends OrdersException
{
    public static function forOrder(int $orderId): self
    {
        return new self("You do not own the order with ID {$orderId}.");
    }

    public function render(): JsonResponse
    {
        return new JsonResponse(
            data: ['message' => $this->getMessage()],
            status: 403,
        );
    }
}
```

## HTTP statuses

| Status | When | Example |
|--------|------|---------|
| 404 | Row of another module that a cross-module read (ISO-007) does not find | `CustomerNotFoundException::forId($id)` |
| 403 | Authorization failure | `NotOrderOwnerException` |
| 409 | State conflict (default) | `OrderAlreadyCancelledException` |
| 422 | Invalid input | `QuantityOutOfRangeException` |

## Rules

- The base exception lives at the module root; specific exceptions live in entity
  concept folders.
- A missing row of the module's own models needs no exception. Use `findOrFail()` or
  a `findByXOrFail()` model method, and Laravel answers 404 (MD-030 in
  `.ai/rules/models-domain.md`).
- Always use a named constructor. Never `throw new Exception('message')`.
- Every business-rule exception has a test that asserts the rendered HTTP status
  at the route level. A test that only calls `expectException()` cannot catch a
  wrong status code (`.ai/rules/testing.md`).
- An expected domain exception answering an HTTP client is a 4xx, not an incident.
  The same exception killing a queued job or a listener is an incident and must
  still be reported.
