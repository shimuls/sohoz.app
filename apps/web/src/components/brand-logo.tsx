import Link from "next/link";

type Props = {
  /** Pass null to render without a link wrapper */
  href?: string | null;
  /** Use light variant (white + orange) on dark backgrounds */
  variant?: "default" | "light";
  className?: string;
  /** Tighter height for sticky headers */
  compact?: boolean;
  priority?: boolean;
};

export function BrandLogo({
  href = "/",
  variant = "default",
  className = "",
  compact = false,
  priority = false,
}: Props) {
  const src = compact
    ? variant === "light"
      ? "/sohoz-mark-light.png"
      : "/sohoz-mark.png"
    : variant === "light"
      ? "/sohoz-logo-light.png"
      : "/sohoz-logo.png";
  const img = (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt="Sohoj.app"
      width={compact ? 280 : 320}
      height={compact ? 120 : 190}
      className={
        compact
          ? `h-8 w-auto object-contain object-left sm:h-9 ${className}`
          : `h-auto w-full max-w-[240px] object-contain object-left sm:max-w-[320px] ${className}`
      }
      decoding="async"
      {...(priority ? { fetchPriority: "high" as const } : {})}
    />
  );

  if (!href) return img;
  return (
    <Link href={href} className="inline-flex shrink-0" aria-label="Sohoj.app home">
      {img}
    </Link>
  );
}
