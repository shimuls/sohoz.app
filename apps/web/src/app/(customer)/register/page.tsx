"use client";

import Link from "next/link";
import { useState } from "react";
import { BrandLogo } from "@/components/brand-logo";
import { api } from "@/lib/api";

export default function RegisterPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [challengeId, setChallengeId] = useState<string | null>(null);
  const [mockOtp, setMockOtp] = useState<string | null>(null);
  const [otp, setOtp] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function onRegister(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const result = await api<{
      challenge_id: string;
      mock_otp?: string;
    }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
    if (result.error) {
      setError(result.error);
      return;
    }
    setChallengeId(result.data!.challenge_id);
    setMockOtp(result.data!.mock_otp ?? null);
    setMessage("Account created. Enter the OTP to activate.");
  }

  async function onVerify(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const result = await api("/api/auth/verify-otp", {
      method: "POST",
      body: JSON.stringify({ challenge_id: challengeId, code: otp }),
    });
    if (result.error) {
      setError(result.error);
      return;
    }
    setMessage("Verified. You can sign in.");
  }

  return (
    <main className="mx-auto min-h-screen max-w-md px-6 py-16">
      <BrandLogo className="max-w-[240px]" />
      <h1 className="mt-6 text-xl font-semibold text-navy">Create account</h1>

      {!challengeId ? (
        <form onSubmit={onRegister} className="mt-8 space-y-4">
          <label className="block text-sm">
            Full name
            <input
              className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </label>
          <label className="block text-sm">
            Email
            <input
              type="email"
              required
              className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </label>
          <label className="block text-sm">
            Password
            <input
              type="password"
              required
              minLength={8}
              className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </label>
          <button type="submit" className="bg-orange px-4 py-2 font-semibold text-white">
            Register
          </button>
        </form>
      ) : (
        <form onSubmit={onVerify} className="mt-8 space-y-4">
          {mockOtp && (
            <p className="border border-orange/40 bg-orange/10 px-3 py-2 text-sm">
              MOCK OTP (dev only): <strong>{mockOtp}</strong>
            </p>
          )}
          <label className="block text-sm">
            OTP code
            <input
              required
              className="mt-1 w-full border border-navy/20 bg-white px-3 py-2"
              value={otp}
              onChange={(e) => setOtp(e.target.value)}
            />
          </label>
          <button type="submit" className="bg-orange px-4 py-2 font-semibold text-white">
            Verify
          </button>
        </form>
      )}

      {error && <p className="mt-4 text-sm text-red-700">{error}</p>}
      {message && <p className="mt-4 text-sm text-navy">{message}</p>}
      <p className="mt-8 text-sm text-muted">
        Already registered? <Link href="/login">Sign in</Link>
      </p>
    </main>
  );
}
