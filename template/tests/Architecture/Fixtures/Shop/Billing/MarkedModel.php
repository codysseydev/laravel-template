<?php

declare(strict_types=1);

namespace Tests\Architecture\Fixtures\Shop\Billing;

use Framework\Events\PublishedEvent;
use Illuminate\Database\Eloquent\Model;

final class MarkedModel extends Model implements PublishedEvent {}
