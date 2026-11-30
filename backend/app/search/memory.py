"""MOCK in-memory search adapter — used when SEARCH_BACKEND=memory."""

from __future__ import annotations

import logging
from decimal import Decimal

from app.search.port import SearchDocument, SearchPort, SearchQuery, SearchResult

logger = logging.getLogger(__name__)


class MemorySearchAdapter(SearchPort):
    """Labeled MOCK. Not durable across process restarts."""

    def __init__(self) -> None:
        self._docs: dict[str, SearchDocument] = {}
        logger.warning("[MOCK SEARCH] Using in-memory search adapter (SEARCH_BACKEND=memory)")

    @property
    def backend_name(self) -> str:
        return "memory-mock"

    async def index(self, document: SearchDocument) -> None:
        if document.status != "PUBLISHED" or document.quantity_available <= 0:
            self._docs.pop(document.listing_id, None)
            return
        self._docs[document.listing_id] = document

    async def delete(self, listing_id: str) -> None:
        self._docs.pop(listing_id, None)

    async def search(self, query: SearchQuery) -> SearchResult:
        items = list(self._docs.values())
        if query.q:
            q = query.q.lower()
            items = [
                d
                for d in items
                if q in d.title.lower() or q in d.description.lower()
            ]
        if query.category_id:
            items = [d for d in items if d.category_id == query.category_id]
        if query.brand_id:
            items = [d for d in items if d.brand_id == query.brand_id]
        if query.condition_type:
            items = [d for d in items if d.condition_type == query.condition_type]
        if query.min_price is not None:
            items = [d for d in items if d.price >= query.min_price]
        if query.max_price is not None:
            items = [d for d in items if d.price <= query.max_price]

        if query.sort == "price_asc":
            items.sort(key=lambda d: d.price)
        elif query.sort == "price_desc":
            items.sort(key=lambda d: d.price, reverse=True)
        elif query.sort == "relevance" and query.q:
            q = query.q.lower()
            items.sort(key=lambda d: (0 if q in d.title.lower() else 1, d.title.lower()))
        else:
            # newest — no created_at in doc; stable by title as stand-in; callers hydrate from DB
            items.sort(key=lambda d: d.title.lower(), reverse=True)

        total = len(items)
        start = max(query.page - 1, 0) * query.page_size
        end = start + query.page_size
        page_items = items[start:end]
        return SearchResult(
            listing_ids=[d.listing_id for d in page_items],
            total=total,
            backend=self.backend_name,
        )

    async def reindex(self, documents: list[SearchDocument]) -> int:
        self._docs.clear()
        count = 0
        for doc in documents:
            await self.index(doc)
            if doc.listing_id in self._docs:
                count += 1
        return count


# Module-level singleton so uvicorn reload workers in same process share state during tests.
_memory_singleton: MemorySearchAdapter | None = None


def get_memory_search() -> MemorySearchAdapter:
    global _memory_singleton
    if _memory_singleton is None:
        _memory_singleton = MemorySearchAdapter()
    return _memory_singleton
