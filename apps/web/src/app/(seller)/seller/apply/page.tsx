"use client";

import Link from "next/link";
import { useState } from "react";
import { api } from "@/lib/api";

export default function SellerApplyPage() {
  const [legalName, setLegalName] = useState("");
  const [sellerType, setSellerType] = useState("INDIVIDUAL");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const result = await api<{ id: string; status: string }>("/api/seller/applications", {
      method: "POST",
      body: JSON.stringify({
        seller_type: sellerType,
        legal_name: legalName,
      }),
    });
    if (result.error) {
      setError(result.error);
      return;
    }
    setMessage(`Application ${result.data!.id} submitted (${result.data!.status}).`);
  }

  return (
    <main className="mx-auto min-h-screen max-w-md px-6 py-16">
      <p className="font-[family-name:var(--font-display)] text-3xl font-semibold text-navy">
        SOHOZ.APP
      </p>
      <h1 className="mt-6 text-xl font-semibold text-navy">Seller application</h1>
      <form onSubmit={onSubmit} className="mt-8 space-y-4">
        <label className="block text-sm">
          Seller type
          <select
            className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
            value={sellerType}
            onChange={(e) => setSellerType(e.target.value)}
          >
            <option value="INDIVIDUAL">Individual</option>
            <option value="BUSINESS">Business</option>
          </select>
        </label>
        <label className="block text-sm">
          Legal name
          <input
            required
            className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
            value={legalName}
            onChange={(e) => setLegalName(e.target.value)}
          />
        </label>
        <button type="submit" className="bg-orange px-4 py-2 font-semibold text-white">
          Submit application
        </button>
      </form>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
      {message && <p className="mt-4 text-sm text-navy">{message}</p>}
      <p className="mt-8 text-sm">
        <Link href="/account">Back to account</Link>
      </p>
    </main>
  );
}
