<?php

declare(strict_types=1);

namespace App\Supplier;

use Symfony\Contracts\HttpClient\HttpClientInterface;

final readonly class SupplierClient
{
    public function __construct(private HttpClientInterface $supplierClient)
    {
    }

    /** @return list<array{sku: string, stock: int}> */
    public function fetch(): array
    {
        return $this->supplierClient->request('GET', '/stock')->toArray();
    }
}
