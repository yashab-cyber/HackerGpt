"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Shield, Lock } from "lucide-react";
import { apiFetch, ApiError } from "@/services/api";
import { useAuthStore } from "@/stores/auth-store";
import { Button, Card, Input } from "@/components/ui/primitives";
import type { User } from "@/types";

export default function LoginPage() {
  const router = useRouter();
  const setSession = useAuthStore((s) => s.setSession);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [mfaStep, setMfaStep] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiFetch<{
        access_token: string;
        refresh_token: string;
        user: User;
      }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password, mfa_code: mfaStep ? mfaCode : undefined }),
      });
      setSession(res.access_token, res.refresh_token, res.user);
      router.replace("/");
    } catch (err) {
      if (err instanceof ApiError && err.message === "MFA_REQUIRED") {
        setMfaStep(true);
        setError("Enter the 6-digit TOTP code from your authenticator app.");
      } else {
        setError(err instanceof Error ? err.message : "Sign in failed.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#06090c] p-4 relative overflow-hidden">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(34,255,136,0.08),transparent_45%)] pointer-events-none" />
      <Card className="w-full max-w-md relative z-10 p-7 border-[#223040]">
        <div className="flex items-center gap-3 mb-6">
          <div className="w-10 h-10 rounded-xl bg-[#22ff88]/15 border border-[#22ff88]/40 flex items-center justify-center text-[#22ff88]">
            <Shield className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">
              Hack<span className="text-[#22ff88]">GPT</span>
            </h1>
            <p className="text-xs text-[#8b9bb0] font-mono">Authorized Security Assessment Console</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs text-[#94a3b8] mb-1.5">Work Email</label>
            <Input
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="analyst@organization.com"
            />
          </div>
          <div>
            <label className="block text-xs text-[#94a3b8] mb-1.5">Password</label>
            <Input
              type="password"
              required
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••••••"
            />
          </div>
          {mfaStep && (
            <div>
              <label className="block text-xs text-[#22ff88] mb-1.5 flex items-center gap-1.5">
                <Lock className="w-3.5 h-3.5" /> TOTP Authenticator Code
              </label>
              <Input
                inputMode="numeric"
                maxLength={6}
                required
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                placeholder="123456"
                className="font-mono tracking-[0.25em]"
              />
            </div>
          )}

          {error && (
            <div className="text-xs text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
              {error}
            </div>
          )}

          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Authenticating..." : mfaStep ? "Verify & Sign In" : "Sign In"}
          </Button>
        </form>

        <p className="text-xs text-[#8b9bb0] text-center mt-5">
          New organization?{" "}
          <Link href="/register" className="text-[#22ff88] hover:underline font-medium">
            Create workspace
          </Link>
        </p>
      </Card>
    </div>
  );
}
