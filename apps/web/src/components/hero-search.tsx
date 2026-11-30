"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";

export function HeroSearch() {
  const router = useRouter();
  const [q, setQ] = useState("");

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    const query = q.trim();
    router.push(query ? `/browse?q=${encodeURIComponent(query)}` : "/browse");
  }

  return (
    <form onSubmit={onSubmit} className="mt-4 w-full max-w-xl" role="search">
      <label htmlFor="hero-search" className="sr-only">
        Search the marketplace
      </label>
      <div className="flex overflow-hidden rounded-sm border border-white/25 bg-white/95 shadow-[0_12px_30px_rgba(0,0,0,0.2)] backdrop-blur transition focus-within:ring-2 focus-within:ring-orange">
        <input
          id="hero-search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search mobiles, fashion, home & more"
          className="min-w-0 flex-1 bg-transparent px-3.5 py-2.5 text-sm text-navy outline-none placeholder:text-muted sm:px-4 sm:text-base"
        />
        <button
          type="submit"
          className="bg-orange px-5 text-sm font-semibold text-white transition hover:brightness-110 sm:px-6"
        >
          Search
        </button>
      </div>
    </form>
  );
}
