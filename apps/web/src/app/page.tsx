import Link from "next/link";
import { BrandLogo } from "@/components/brand-logo";
import { HeroSearch } from "@/components/hero-search";
import { MarketplaceFooter } from "@/components/marketplace-footer";
import { MarketplaceHeader } from "@/components/marketplace-header";
import { mediaUrl, serverApi } from "@/lib/api";

type Category = {
  id: string;
  name: string;
  slug: string;
  parent_id: string | null;
  depth: number;
};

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
};

function listingImage(listing: Listing): string | null {
  const media = listing.media.find((m) => m.is_primary) ?? listing.media[0];
  return media ? mediaUrl(media.url) : null;
}

export default async function HomePage() {
  const [categories, search] = await Promise.all([
    serverApi<Category[]>("/api/catalogue/categories"),
    serverApi<SearchResponse>("/api/listings/search?page_size=8&sort=newest"),
  ]);

  const topCategories = (categories ?? [])
    .filter((c) => c.depth === 0 || !c.parent_id)
    // Hide leftover Stage-2 test categories like "Electronics fb1802"
    .filter((c) => !/\s[a-f0-9]{6}$/i.test(c.name))
    .slice(0, 6);
  const featured = search?.items ?? [];
  const heroImages = featured
    .map(listingImage)
    .filter((url): url is string => Boolean(url))
    .slice(0, 6);

  return (
    <div className="min-h-screen">
      <MarketplaceHeader />

      {/* First viewport: brand + search + one visual plane */}
      <section className="relative isolate overflow-hidden">
        <div className="absolute inset-0 grid grid-cols-2 grid-rows-3 sm:grid-cols-3 sm:grid-rows-2">
          {heroImages.length > 0
            ? heroImages.map((src, i) => (
                // eslint-disable-next-line @next/next/no-img-element
                <img
                  key={`${src}-${i}`}
                  src={src}
                  alt=""
                  className="sohoz-hero-tile h-full w-full object-cover"
                  style={{ animationDelay: `${i * 90}ms` }}
                />
              ))
            : Array.from({ length: 6 }).map((_, i) => (
                <div
                  key={i}
                  className="bg-gradient-to-br from-navy to-[#16325a]"
                  style={{ opacity: 0.85 - i * 0.08 }}
                />
              ))}
        </div>
        <div
          aria-hidden
          className="absolute inset-0 bg-[linear-gradient(105deg,rgba(11,31,58,0.92)_0%,rgba(11,31,58,0.72)_45%,rgba(11,31,58,0.35)_100%)]"
        />

        <div className="relative mx-auto flex max-w-6xl flex-col justify-center px-4 py-1 sm:px-6 lg:px-8">
          <div className="sohoz-rise max-w-lg">
            <BrandLogo href={null} variant="light" className="max-w-[340px] sm:max-w-[400px]" priority />
          </div>
          <div className="sohoz-rise" style={{ animationDelay: "140ms" }}>
            <HeroSearch />
          </div>
          <div className="sohoz-rise mt-1 flex flex-wrap gap-2" style={{ animationDelay: "200ms" }}>
            <Link
              href="/browse"
              className="inline-flex items-center bg-white px-4 py-2.5 text-sm font-semibold text-navy transition hover:bg-[#f7f6f3]"
            >
              Start shopping
            </Link>
            <Link
              href="/seller/apply"
              className="inline-flex items-center border border-white/40 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/10"
            >
              Sell on SOHOZ
            </Link>
          </div>
        </div>
      </section>

      {/* Categories */}
      <section className="mx-auto max-w-6xl px-4 py-1 sm:px-6 lg:px-8">
        <div className="flex items-end justify-end gap-3">
          <Link href="/browse" className="shrink-0 text-sm font-semibold text-orange hover:underline">
            See all
          </Link>
        </div>
        <ul className="mt-1 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
          {topCategories.map((cat) => (
            <li key={cat.id}>
              <Link
                href={`/browse?category_id=${cat.id}`}
                className="group flex h-full flex-col justify-between border border-navy/10 bg-white/70 px-3 py-1 transition hover:border-orange/50 hover:bg-white"
              >
                <span className="text-sm font-semibold text-navy group-hover:text-orange">
                  {cat.name}
                </span>
                <span className="mt-1 text-xs text-muted">Shop now →</span>
              </Link>
            </li>
          ))}
          {topCategories.length === 0 && (
            <li className="col-span-full text-sm text-muted">
              Categories will appear after demo seed or catalogue setup.
            </li>
          )}
        </ul>
      </section>

      {/* Featured from marketplace */}
      <section className="border-y border-navy/10 bg-white/50">
        <div className="mx-auto max-w-6xl px-4 py-1 sm:px-6 lg:px-8">
          <div className="flex items-end justify-between gap-3">
            <div>
              <h2 className="font-[family-name:var(--font-display)] text-2xl font-semibold text-navy sm:text-[1.75rem]">
                Fresh on SOHOZ
              </h2>
              <p className="mt-1 text-sm text-muted">
                Recently published listings from sellers across the marketplace.
              </p>
            </div>
            <Link href="/browse" className="shrink-0 text-sm font-semibold text-orange hover:underline">
              Browse more
            </Link>
          </div>

          <ul className="mt-1 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
            {featured.map((item) => {
              const image = listingImage(item);
              return (
                <li key={item.id}>
                  <Link
                    href={`/listings/${item.id}`}
                    className="group block h-full overflow-hidden border border-navy/10 bg-white transition hover:border-navy/25"
                  >
                    <div className="aspect-[4/3] overflow-hidden bg-navy/5">
                      {image ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={image}
                          alt=""
                          className="h-full w-full object-cover transition duration-500 group-hover:scale-[1.03]"
                        />
                      ) : (
                        <div className="flex h-full items-center justify-center text-sm text-muted">
                          No image
                        </div>
                      )}
                    </div>
                    <div className="space-y-0.5 px-3 py-1">
                      <p className="line-clamp-2 text-sm font-semibold leading-snug text-navy group-hover:text-orange">
                        {item.title}
                      </p>
                      <p className="text-sm font-semibold text-navy">
                        {item.currency} {Number(item.price).toLocaleString("en-BD")}
                      </p>
                      <p className="text-[11px] uppercase tracking-wide text-muted">
                        {item.condition_type}
                      </p>
                    </div>
                  </Link>
                </li>
              );
            })}
          </ul>

          {featured.length === 0 && (
            <p className="mt-1 text-sm text-muted">
              No published listings yet. Run{" "}
              <code className="rounded bg-navy/5 px-1">scripts/seed-demo.ps1</code> to load demo data.
            </p>
          )}
        </div>
      </section>

      {/* Sell CTA */}
      <section className="mx-auto max-w-6xl px-4 py-1 sm:px-6 lg:px-8">
        <div className="relative overflow-hidden bg-navy px-5 py-1 text-white sm:px-10">
          <div
            aria-hidden
            className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-orange/30 blur-3xl"
          />
          <h2 className="relative font-[family-name:var(--font-display)] text-2xl font-semibold sm:text-3xl">
            Turn your shelf into a storefront
          </h2>
          <p className="relative mt-1 max-w-xl text-sm text-[#b8c0cb]">
            List new or used items, connect your own payment account, and reach buyers across Bangladesh.
          </p>
          <div className="relative mt-1 flex flex-wrap gap-2">
            <Link
              href="/seller/apply"
              className="bg-orange px-4 py-2.5 text-sm font-semibold text-white transition hover:brightness-110"
            >
              Start selling
            </Link>
            <Link
              href="/register"
              className="border border-white/30 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-white/10"
            >
              Create a free account
            </Link>
          </div>
        </div>
      </section>

      <MarketplaceFooter />
    </div>
  );
}
