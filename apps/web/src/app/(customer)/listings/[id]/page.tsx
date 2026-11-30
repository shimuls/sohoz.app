"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { MarketplaceFooter } from "@/components/marketplace-footer";
import { MarketplaceHeader } from "@/components/marketplace-header";
import { api, mediaUrl } from "@/lib/api";

type Listing = {
  id: string;
  title: string;
  description: string;
  price: string;
  currency: string;
  condition_type: string;
  condition_grade?: string;
  status: string;
  media: { url: string; is_primary: boolean }[];
  inventory?: { quantity_available: number };
};

export default function ListingDetailPage() {
  const params = useParams<{ id: string }>();
  const [listing, setListing] = useState<Listing | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    void (async () => {
      const result = await api<Listing>(`/api/listings/${params.id}`);
      if (result.error) {
        setError(result.error);
        return;
      }
      setListing(result.data ?? null);
    })();
  }, [params.id]);

  const image = listing?.media.find((m) => m.is_primary) ?? listing?.media[0];

  return (
    <div className="min-h-screen">
      <MarketplaceHeader compact />
      <main className="mx-auto max-w-3xl px-4 py-6 sm:px-6">
        {error && <p className="text-sm text-red-700">{error}</p>}
        {listing && (
          <article>
            {image && (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={mediaUrl(image.url)}
                alt=""
                className="mb-4 max-h-80 w-full object-cover"
              />
            )}
            <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold leading-snug text-navy sm:text-[1.75rem]">
              {listing.title}
            </h1>
            <p className="mt-2 text-xl font-semibold text-navy">
              {listing.currency} {Number(listing.price).toLocaleString("en-BD")}
            </p>
            <p className="mt-1 text-sm text-muted">
              {listing.condition_type}
              {listing.condition_grade ? ` · ${listing.condition_grade}` : ""}
              {listing.inventory
                ? ` · ${listing.inventory.quantity_available} available`
                : ""}
            </p>
            <p className="mt-4 whitespace-pre-wrap text-sm leading-relaxed text-navy/90">
              {listing.description}
            </p>
          </article>
        )}
        <p className="mt-6 text-sm">
          <Link href="/browse" className="font-semibold text-orange hover:underline">
            Back to browse
          </Link>
        </p>
      </main>
      <MarketplaceFooter />
    </div>
  );
}
