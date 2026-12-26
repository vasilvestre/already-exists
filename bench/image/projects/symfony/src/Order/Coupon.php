<?php

declare(strict_types=1);

namespace App\Order;

final readonly class Coupon
{
    public function __construct(
        public string $code,
        public int $percent,
        public \DateTimeImmutable $endsAt,
    ) {
    }

    public function apply(int $cents): int
    {
        return $cents - intdiv($cents * $this->percent, 100);
    }
}
