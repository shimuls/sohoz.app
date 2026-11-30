"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { MarketplaceFooter } from "@/components/marketplace-footer";
import { MarketplaceHeader } from "@/components/marketplace-header";
import { api, mediaUrl } from "@/lib/api";

type Listing = {
  id: string;
  title: string;
  price: string;
  currency: string;
  condition_type: string;
  media: { url: string; is_primary: boolean }[];
};

type SearchResponse = {
  items: Listing[];
  total: number;
  backend: string;
};

function BrowseInner() {
  const router = useRouter();
  const params = useSearchParams();
  const [q, setQ] = useState(params.get("q") ?? "");
  const [data, setData] = useState<SearchResponse | null>(null);
  const [error, setError] = useState("");

  async function runSearch(overrides?: Record<string, string>) {
    setError("");
    const next = new URLSearchParams();
    const query = overrides?.q ?? q;
    const categoryId = overrides?.category_id ?? params.get("category_id") ?? "";
    const condition = overrides?.condition_type ?? params.get("condition_type") ?? "";
    if (query) next.set("q", query);
    if (categoryId) next.set("category_id", categoryId);
    if (condition) next.set("condition_type", condition);

    const result = await api<SearchResponse>(`/api/listings/search?${next}`);
    if (result.error) {
      setError(result.error);
      return;
    }
    setData(result.data ?? null);
  }

  useEffect(() => {
    setQ(params.get("q") ?? "");
    void runSearch({
      q: params.get("q") ?? "",
      category_id: params.get("category_id") ?? "",
      condition_type: params.get("condition_type") ?? "",
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const next = new URLSearchParams(params.toString());
    if (q.trim()) next.set("q", q.trim());
    else next.delete("q");
    router.push(`/browse?${next}`);
  }

  return (
    <div className="min-h-screen">
      <MarketplaceHeader compact />
      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 lg:px-8">
        <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold text-navy">
          Browse listings
        </h1>
        <form onSubmit={onSubmit} className="mt-4 flex flex-wrap gap-2" role="search">
          <input
            className="min-w-[220px] flex-1 border border-navy/20 bg-white px-3 py-2 text-sm"
            placeholder="Search"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            aria-label="Search listings"
          />
          <button type="submit" className="bg-orange px-4 py-2 text-sm font-semibold text-white">
            Search
          </button>
        </form>
        {data && (
          <p className="mt-2 text-xs text-muted">
            {data.total} results
          </p>
        )}
        {error && <p className="mt-3 text-sm text-red-700">{error}</p>}
        <ul className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {data?.items.map((item) => {
            const image = item.media.find((m) => m.is_primary) ?? item.media[0];
            return (
              <li key={item.id}>
                <Link
                  href={`/listings/${item.id}`}
                  className="block h-full border border-navy/10 bg-white transition hover:border-navy/25"
                >
                  <div className="aspect-[4/3] bg-navy/5">
                    {image ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img
                        src={mediaUrl(image.url)}
                        alt=""
                        className="h-full w-full object-cover"
                      />
                    ) : null}
                  </div>
                  <div className="space-y-0.5 px-3 py-2.5">
                    <p className="line-clamp-2 text-sm font-semibold leading-snug text-navy">{item.title}</p>
                    <p className="text-sm font-semibold">
                      {item.currency} {Number(item.price).toLocaleString("en-BD")}
                    </p>
                    <p className="text-[11px] text-muted">{item.condition_type}</p>
                  </div>
                </Link>
              </li>
            );
          })}
        </ul>
      </main>
      <MarketplaceFooter />
    </div>
  );
}

export default function BrowsePage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-muted">Loading browse…</div>}>
      <BrowseInner />
    </Suspense>
  );
}
