"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Me = {
  email?: string;
  full_name?: string;
  status: string;
  roles: { code: string }[];
};

export default function AccountPage() {
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    void (async () => {
      const result = await api<Me>("/api/me");
      if (result.error) {
        setError(result.error);
        return;
      }
      setMe(result.data ?? null);
    })();
  }, []);

  async function logout() {
    await api("/api/auth/logout", { method: "POST" });
    window.location.href = "/login";
  }

  return (
    <main className="mx-auto min-h-screen max-w-lg px-6 py-16">
      <p className="font-[family-name:var(--font-display)] text-3xl font-semibold text-navy">
        SOHOZ.APP
      </p>
      <h1 className="mt-6 text-xl font-semibold text-navy">Your account</h1>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
      {me && (
        <div className="mt-6 space-y-2 text-sm text-navy">
          <p>{me.full_name || "No name set"}</p>
          <p>{me.email}</p>
          <p>Status: {me.status}</p>
          <p>Roles: {me.roles.map((r) => r.code).join(", ")}</p>
        </div>
      )}
      <div className="mt-8 flex flex-wrap gap-3">
        <Link href="/browse" className="bg-orange px-4 py-2 text-sm font-semibold text-white">
          Browse
        </Link>
        <Link href="/seller/listings" className="bg-navy px-4 py-2 text-sm font-semibold text-white">
          My listings
        </Link>
        <Link href="/seller/apply" className="border border-navy/30 px-4 py-2 text-sm">
          Become a seller
        </Link>
        <Link href="/admin/applications" className="border border-navy/30 px-4 py-2 text-sm">
          Admin review
        </Link>
        <button type="button" onClick={logout} className="bg-orange px-4 py-2 text-sm font-semibold text-white">
          Sign out
        </button>
      </div>
    </main>
  );
}
