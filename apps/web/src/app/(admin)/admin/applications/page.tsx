"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Application = {
  id: string;
  status: string;
  notes?: string;
};

export default function AdminApplicationsPage() {
  const [apps, setApps] = useState<Application[]>([]);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function load() {
    const result = await api<Application[]>("/api/admin/seller-applications");
    if (result.error) {
      setError(result.error);
      return;
    }
    setApps(result.data ?? []);
  }

  useEffect(() => {
    void load();
  }, []);

  async function review(id: string, action: string) {
    setError("");
    setMessage("");
    const result = await api(`/api/admin/seller-applications/${id}/review`, {
      method: "POST",
      body: JSON.stringify({ action, reason: `${action} via admin UI` }),
    });
    if (result.error) {
      setError(result.error);
      return;
    }
    setMessage(`Updated ${id}`);
    await load();
  }

  return (
    <main className="mx-auto min-h-screen max-w-2xl px-6 py-16">
      <p className="font-[family-name:var(--font-display)] text-3xl font-semibold text-navy">
        SOHOZ.APP
      </p>
      <h1 className="mt-6 text-xl font-semibold text-navy">Seller applications</h1>
      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
      {message && <p className="mt-4 text-sm text-navy">{message}</p>}
      <ul className="mt-8 space-y-4">
        {apps.map((app) => (
          <li key={app.id} className="border border-navy/15 bg-white/70 p-4">
            <p className="text-sm font-medium text-navy">{app.id}</p>
            <p className="text-sm text-muted">Status: {app.status}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                className="bg-navy px-3 py-1 text-sm text-white"
                onClick={() => review(app.id, "UNDER_REVIEW")}
              >
                Under review
              </button>
              <button
                type="button"
                className="bg-orange px-3 py-1 text-sm text-white"
                onClick={() => review(app.id, "APPROVE")}
              >
                Approve
              </button>
              <button
                type="button"
                className="border border-navy/30 px-3 py-1 text-sm"
                onClick={() => review(app.id, "REJECT")}
              >
                Reject
              </button>
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-8 text-sm">
        <Link href="/account">Back to account</Link>
      </p>
    </main>
  );
}
