"""OpenSearch search adapter. Requires SEARCH_BACKEND=opensearch and a reachable cluster."""

from __future__ import annotations

import logging
from decimal import Decimal

import httpx

from app.core.config import settings
from app.search.port import SearchDocument, SearchPort, SearchQuery, SearchResult

logger = logging.getLogger(__name__)


class OpenSearchAdapter(SearchPort):
    def __init__(self) -> None:
        self.base = settings.opensearch_url.rstrip("/")
        self.index = settings.search_index_name

    @property
    def backend_name(self) -> str:
        return "opensearch"

    async def _ensure_index(self, client: httpx.AsyncClient) -> None:
        resp = await client.head(f"{self.base}/{self.index}")
        if resp.status_code == 404:
            await client.put(
                f"{self.base}/{self.index}",
                json={
                    "mappings": {
                        "properties": {
                            "listing_id": {"type": "keyword"},
                            "title": {"type": "text"},
                            "description": {"type": "text"},
                            "category_id": {"type": "keyword"},
                            "brand_id": {"type": "keyword"},
                            "store_id": {"type": "keyword"},
                            "condition_type": {"type": "keyword"},
                            "price": {"type": "double"},
                            "currency": {"type": "keyword"},
                            "status": {"type": "keyword"},
                            "quantity_available": {"type": "integer"},
                            "slug": {"type": "keyword"},
                        }
                    }
                },
            )

    async def index(self, document: SearchDocument) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await self._ensure_index(client)
            if document.status != "PUBLISHED" or document.quantity_available <= 0:
                await client.delete(
                    f"{self.base}/{self.index}/_doc/{document.listing_id}",
                )
                return
            await client.put(
                f"{self.base}/{self.index}/_doc/{document.listing_id}",
                json={
                    "listing_id": document.listing_id,
                    "title": document.title,
                    "description": document.description,
                    "category_id": document.category_id,
                    "brand_id": document.brand_id,
                    "store_id": document.store_id,
                    "condition_type": document.condition_type,
                    "price": float(document.price),
                    "currency": document.currency,
                    "status": document.status,
                    "quantity_available": document.quantity_available,
                    "slug": document.slug,
                },
            )

    async def delete(self, listing_id: str) -> None:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.delete(f"{self.base}/{self.index}/_doc/{listing_id}")

    async def search(self, query: SearchQuery) -> SearchResult:
        must: list[dict] = [{"term": {"status": "PUBLISHED"}}]
        if query.q:
            must.append(
                {
                    "multi_match": {
                        "query": query.q,
                        "fields": ["title^3", "description"],
                    }
                }
            )
        if query.category_id:
            must.append({"term": {"category_id": query.category_id}})
        if query.brand_id:
            must.append({"term": {"brand_id": query.brand_id}})
        if query.condition_type:
            must.append({"term": {"condition_type": query.condition_type}})
        filters: list[dict] = [{"range": {"quantity_available": {"gt": 0}}}]
        if query.min_price is not None or query.max_price is not None:
            price_range: dict = {}
            if query.min_price is not None:
                price_range["gte"] = float(query.min_price)
            if query.max_price is not None:
                price_range["lte"] = float(query.max_price)
            filters.append({"range": {"price": price_range}})

        sort: list[dict]
        if query.sort == "price_asc":
            sort = [{"price": "asc"}]
        elif query.sort == "price_desc":
            sort = [{"price": "desc"}]
        elif query.sort == "relevance":
            sort = ["_score"]
        else:
            sort = [{"_doc": "desc"}]

        body = {
            "query": {"bool": {"must": must, "filter": filters}},
            "from": max(query.page - 1, 0) * query.page_size,
            "size": query.page_size,
            "sort": sort,
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            await self._ensure_index(client)
            resp = await client.post(f"{self.base}/{self.index}/_search", json=body)
            resp.raise_for_status()
            payload = resp.json()
            hits = payload.get("hits", {})
            total = hits.get("total", {}).get("value", 0)
            ids = [h["_source"]["listing_id"] for h in hits.get("hits", [])]
            return SearchResult(listing_ids=ids, total=total, backend=self.backend_name)

    async def reindex(self, documents: list[SearchDocument]) -> int:
        count = 0
        for doc in documents:
            await self.index(doc)
            if doc.status == "PUBLISHED" and doc.quantity_available > 0:
                count += 1
        return count
