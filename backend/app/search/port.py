"""Search port — MySQL remains authoritative; search is a derived index."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class SearchDocument:
    listing_id: str
    title: str
    description: str
    category_id: str
    brand_id: str | None
    store_id: str
    condition_type: str
    price: Decimal
    currency: str
    status: str
    quantity_available: int
    slug: str


@dataclass
class SearchQuery:
    q: str | None = None
    category_id: str | None = None
    brand_id: str | None = None
    condition_type: str | None = None
    min_price: Decimal | None = None
    max_price: Decimal | None = None
    sort: str = "newest"  # newest | price_asc | price_desc | relevance
    page: int = 1
    page_size: int = 20


@dataclass
class SearchResult:
    listing_ids: list[str] = field(default_factory=list)
    total: int = 0
    backend: str = "unknown"


class SearchPort(ABC):
    @abstractmethod
    async def index(self, document: SearchDocument) -> None:
        raise NotImplementedError

    @abstractmethod
    async def delete(self, listing_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    async def search(self, query: SearchQuery) -> SearchResult:
        raise NotImplementedError

    @abstractmethod
    async def reindex(self, documents: list[SearchDocument]) -> int:
        raise NotImplementedError

    @property
    @abstractmethod
    def backend_name(self) -> str:
        raise NotImplementedError
