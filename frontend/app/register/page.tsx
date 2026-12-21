"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Shield } from "lucide-react";
import { apiFetch } from "@/services/api";
import { useAuthStore } from "@/stores/auth-store";
import { Button, Card, Input } from "@/components/ui/primitives";
import type { User } from "@/types";

export default function RegisterPage() {
  const router = useRouter();
  const setSession = useAuthStore((s) => s.setSession);
  const [organizationName, setOrganizationName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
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
      }>("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          organization_name: organizationName,
          full_name: fullName,
          email,
          password,
        }),
      });
      setSession(res.access_token, res.refresh_token, res.user);
      router.replace("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed.");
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
            <h1 className="text-xl font-bold text-white tracking-tight">Create Organization</h1>
            <p className="text-xs text-[#8b9bb0] font-mono">Isolated Multi-Tenant HackGPT Workspace</p>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs text-[#94a3b8] mb-1.5">Organization Name</label>
            <Input
              required
              value={organizationName}
              onChange={(e) => setOrganizationName(e.target.value)}
              placeholder="Acme Security Team"
            />
          </div>
          <div>
            <label className="block text-xs text-[#94a3b8] mb-1.5">Full Name</label>
            <Input
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="Jordan Patel"
            />
          </div>
          <div>
            <label className="block text-xs text-[#94a3b8] mb-1.5">Work Email</label>
            <Input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="jordan@acme-sec.io"
            />
          </div>
          <div>
            <label className="block text-xs text-[#94a3b8] mb-1.5">Password (8+ characters)</label>
            <Input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Strong passphrase"
            />
          </div>
          {error && (
            <div className="text-xs text-red-300 bg-red-500/10 border border-red-500/30 rounded-lg px-3 py-2">
              {error}
            </div>
          )}
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? "Provisioning workspace..." : "Create Workspace"}
          </Button>
        </form>

        <p className="text-xs text-[#8b9bb0] text-center mt-5">
          Already have an account?{" "}
          <Link href="/login" className="text-[#22ff88] hover:underline font-medium">
            Sign in
          </Link>
        </p>
      </Card>
    </div>
  );
}
