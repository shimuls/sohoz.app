import Link from "next/link";
import { BrandLogo } from "@/components/brand-logo";

export function MarketplaceFooter() {
  return (
    <footer className="border-t border-navy/10 bg-navy text-[#d7dde5]">
      <div className="mx-auto grid max-w-6xl gap-6 px-4 py-8 sm:grid-cols-3 sm:px-6 lg:px-8">
        <div>
          <BrandLogo variant="light" className="max-w-[180px]" />
          <p className="mt-2 max-w-xs text-sm leading-snug text-[#9aa6b5]">
            Bangladesh-first marketplace for new and used goods.
          </p>
        </div>
        <div>
          <p className="text-sm font-semibold text-white">Shop</p>
          <ul className="mt-2 space-y-1.5 text-sm">
            <li>
              <Link href="/browse" className="hover:text-orange">
                Browse listings
              </Link>
            </li>
            <li>
              <Link href="/browse?condition_type=NEW" className="hover:text-orange">
                New goods
              </Link>
            </li>
            <li>
              <Link href="/browse?condition_type=USED" className="hover:text-orange">
                Used goods
              </Link>
            </li>
          </ul>
        </div>
        <div>
          <p className="text-sm font-semibold text-white">Sell</p>
          <ul className="mt-2 space-y-1.5 text-sm">
            <li>
              <Link href="/seller/apply" className="hover:text-orange">
                Become a seller
              </Link>
            </li>
            <li>
              <Link href="/register" className="hover:text-orange">
                Create account
              </Link>
            </li>
            <li>
              <Link href="/account" className="hover:text-orange">
                Your account
              </Link>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 py-3 text-center text-xs text-[#8b97a8]">
        © {new Date().getFullYear()} SOHOZ.APP · Prices in BDT
      </div>
    </footer>
  );
}
