"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { BrandLogo } from "@/components/brand-logo";

type Props = {
  compact?: boolean;
};

export function MarketplaceHeader({ compact = false }: Props) {
  const router = useRouter();
  const [q, setQ] = useState("");

  function onSearch(e: FormEvent) {
    e.preventDefault();
    const query = q.trim();
    router.push(query ? `/browse?q=${encodeURIComponent(query)}` : "/browse");
  }

  return (
    <header className="sticky top-0 z-40 border-b border-navy/10 bg-[#f7f6f3]/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-2 sm:px-6 lg:px-8">
        <div className="flex items-center gap-3">
          <BrandLogo compact priority />

          <form
            onSubmit={onSearch}
            className="hidden min-w-0 flex-1 md:flex"
            role="search"
          >
            <label className="sr-only" htmlFor="site-search">
              Search SOHOZ
            </label>
            <div className="flex w-full overflow-hidden rounded-sm border border-navy/20 bg-white shadow-sm transition focus-within:border-orange focus-within:ring-2 focus-within:ring-orange/30">
              <input
                id="site-search"
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search for anything"
                className="min-w-0 flex-1 bg-transparent px-3 py-2 text-sm text-navy outline-none placeholder:text-muted"
              />
              <button
                type="submit"
                className="bg-orange px-4 text-sm font-semibold text-white transition hover:brightness-110"
              >
                Search
              </button>
            </div>
          </form>

          <nav className="ml-auto flex items-center gap-2.5 text-sm font-medium text-navy">
            <Link href="/browse" className="hover:text-orange">
              Browse
            </Link>
            <Link href="/seller/apply" className="hover:text-orange">
              Sell
            </Link>
            <Link href="/login" className="hover:text-orange">
              Sign in
            </Link>
            <Link
              href="/register"
              className="bg-navy px-2.5 py-1.5 text-white transition hover:bg-navy/90"
            >
              Register
            </Link>
          </nav>
        </div>

        {!compact && (
          <form onSubmit={onSearch} className="md:hidden" role="search">
            <div className="flex overflow-hidden rounded-sm border border-navy/20 bg-white">
              <input
                value={q}
                onChange={(e) => setQ(e.target.value)}
                placeholder="Search for anything"
                className="min-w-0 flex-1 px-3 py-2 text-sm outline-none"
                aria-label="Search SOHOZ"
              />
              <button type="submit" className="bg-orange px-3.5 text-sm font-semibold text-white">
                Search
              </button>
            </div>
          </form>
        )}
      </div>
    </header>
  );
}
