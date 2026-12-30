<?php

declare(strict_types=1);

namespace Framework\Events;

/**
 * Marks a domain event that other modules may listen to. An event without it stays inside its module.
 */
interface PublishedEvent {}
