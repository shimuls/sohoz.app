"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { BrandLogo } from "@/components/brand-logo";
import { api } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const result = await api("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ identifier, password }),
    });
    if (result.error) {
      setError(result.error);
      return;
    }
    router.push("/account");
  }

  return (
    <main className="mx-auto min-h-screen max-w-md px-6 py-16">
      <BrandLogo className="max-w-[240px]" />
      <h1 className="mt-6 text-xl font-semibold text-navy">Sign in</h1>
      <form onSubmit={onSubmit} className="mt-8 space-y-4">
        <label className="block text-sm">
          Email or mobile
          <input
            required
            className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
          />
        </label>
        <label className="block text-sm">
          Password
          <input
            type="password"
            required
            className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        <button type="submit" className="bg-orange px-4 py-2 font-semibold text-white">
          Sign in
        </button>
      </form>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
      <p className="mt-8 text-sm text-muted">
        New here? <Link href="/register">Create an account</Link>
      </p>
    </main>
  );
}
