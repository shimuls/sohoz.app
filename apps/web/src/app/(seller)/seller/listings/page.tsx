"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Listing = {
  id: string;
  title: string;
  status: string;
  price: string;
  currency: string;
};

export default function SellerListingsPage() {
  const [items, setItems] = useState<Listing[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    void (async () => {
      const result = await api<Listing[]>("/api/seller/listings");
      if (result.error) {
        setError(result.error);
        return;
      }
      setItems(result.data ?? []);
    })();
  }, []);

  return (
    <main className="mx-auto min-h-screen max-w-2xl px-6 py-12">
      <p className="font-[family-name:var(--font-display)] text-3xl font-semibold text-navy">
        SOHOZ.APP
      </p>
      <h1 className="mt-4 text-xl font-semibold text-navy">Your listings</h1>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
      <ul className="mt-8 space-y-3">
        {items.map((item) => (
          <li key={item.id} className="border border-navy/10 bg-white/70 p-4">
            <p className="font-medium text-navy">{item.title}</p>
            <p className="text-sm text-muted">
              {item.currency} {item.price} · {item.status}
            </p>
          </li>
        ))}
      </ul>
      <p className="mt-8 text-sm text-muted">
        Create listings via API docs for now; moderation publishes them to browse.
      </p>
      <p className="mt-4 text-sm">
        <Link href="/account">Account</Link>
      </p>
    </main>
  );
}
