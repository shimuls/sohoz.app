from __future__ import annotations

from app.core.config import settings
from app.search.memory import get_memory_search
from app.search.opensearch_adapter import OpenSearchAdapter
from app.search.port import SearchPort


def get_search_port() -> SearchPort:
    if settings.search_backend == "opensearch":
        return OpenSearchAdapter()
    return get_memory_search()
