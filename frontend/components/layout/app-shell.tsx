"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Bell,
  BookOpen,
  Bot,
  Bug,
  FileText,
  Globe2,
  LayoutDashboard,
  LogOut,
  Menu,
  Plug,
  Search,
  Settings,
  ShieldCheck,
  Wrench,
  X,
} from "lucide-react";
import { useAuthStore } from "@/stores/auth-store";
import { apiFetch } from "@/services/api";
import { cn } from "@/components/ui/primitives";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/assistant", label: "AI Assistant", icon: Bot },
  { href: "/assessments", label: "Assessments", icon: ShieldCheck },
  { href: "/attack-surface", label: "Attack Surface", icon: Globe2 },
  { href: "/vulnerabilities", label: "Vulnerabilities", icon: Bug },
  { href: "/tools", label: "Security Tools", icon: Wrench },
  { href: "/reports", label: "Reports", icon: FileText },
  { href: "/knowledge-base", label: "Knowledge Base", icon: BookOpen },
  { href: "/integrations", label: "Integrations", icon: Plug },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, accessToken, hydrated, clearSession } = useAuthStore();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    if (hydrated && !accessToken) {
      router.replace("/login");
    }
  }, [hydrated, accessToken, router]);

  const { data: notifications = [] } = useQuery({
    queryKey: ["notifications"],
    queryFn: () =>
      apiFetch<Array<{ id: string; title: string; message: string; is_read: boolean; link: string }>>(
        "/notifications"
      ),
    enabled: !!accessToken,
    refetchInterval: 30_000,
  });

  const unread = notifications.filter((n) => !n.is_read).length;

  async function handleLogout() {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    clearSession();
    router.replace("/login");
  }

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (searchQuery.trim()) {
      router.push(`/vulnerabilities?search=${encodeURIComponent(searchQuery.trim())}`);
    }
  }

  if (!hydrated || !accessToken) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#06090c]">
        <div className="flex items-center gap-3 text-sm text-[#8b9bb0] font-mono">
          <span className="w-2.5 h-2.5 rounded-full bg-[#22ff88] animate-pulse" />
          Initializing HackGPT Console...
        </div>
      </div>
    );
  }

  const sidebarContent = (
    <div className="flex flex-col h-full">
      <div className="h-16 px-5 flex items-center justify-between border-b border-[#19222d]">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="w-8 h-8 rounded-lg bg-[#22ff88]/15 border border-[#22ff88]/40 flex items-center justify-center text-[#22ff88] font-mono font-bold text-sm">
            H
          </div>
          <div>
            <div className="text-sm font-bold tracking-wide text-white leading-none">
              Hack<span className="text-[#22ff88]">GPT</span>
            </div>
            <div className="text-[10px] font-mono text-[#64748b] mt-0.5 uppercase tracking-wider">
              SecOps Agent
            </div>
          </div>
        </Link>
        <button className="lg:hidden text-[#8b9bb0]" onClick={() => setMobileOpen(false)}>
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
          const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all",
                active
                  ? "bg-[#22ff88]/12 text-[#22ff88] border border-[#22ff88]/25 font-medium"
                  : "text-[#8b9bb0] hover:text-white hover:bg-[#111923] border border-transparent"
              )}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span>{label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="p-3 border-t border-[#19222d]">
        <div className="px-3 py-2.5 rounded-lg bg-[#0b1016] border border-[#1a2430] mb-2">
          <div className="text-xs font-medium text-white truncate">{user?.full_name}</div>
          <div className="text-[11px] text-[#64748b] truncate font-mono">{user?.organization_name}</div>
          <div className="mt-1 inline-flex items-center gap-1.5 text-[10px] font-mono uppercase text-[#22ff88]">
            <span className="w-1.5 h-1.5 rounded-full bg-[#22ff88]" />
            {user?.role}
          </div>
        </div>
        <button
          onClick={handleLogout}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg text-xs text-[#8b9bb0] hover:text-red-300 hover:bg-red-500/10 transition cursor-pointer"
        >
          <LogOut className="w-3.5 h-3.5" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#06090c]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block w-64 shrink-0 bg-[#090d12] border-r border-[#19222d] sticky top-0 h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/70" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 bg-[#090d12] border-r border-[#19222d] h-full">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 sticky top-0 z-30 bg-[#06090c]/90 backdrop-blur border-b border-[#19222d] px-4 lg:px-6 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <button
              className="lg:hidden p-2 rounded-lg border border-[#1f2b38] text-[#8b9bb0]"
              onClick={() => setMobileOpen(true)}
            >
              <Menu className="w-4 h-4" />
            </button>
            <form onSubmit={handleSearchSubmit} className="relative max-w-md w-full hidden sm:block">
              <Search className="w-4 h-4 text-[#56677c] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search findings, assets, CVEs..."
                className="w-full rounded-lg bg-[#0b1016] border border-[#1b2531] pl-9 pr-3 py-1.5 text-sm text-white placeholder-[#56677c] focus:outline-none focus:border-[#22ff88]/50"
              />
            </form>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center gap-2 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/25 text-[11px] font-mono text-emerald-300">
              <Activity className="w-3 h-3" />
              Scope Guard Active
            </div>

            <div className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 rounded-lg border border-[#1d2835] bg-[#0b1016] text-[#94a3b8] hover:text-white cursor-pointer"
                aria-label="Notifications"
              >
                <Bell className="w-4 h-4" />
                {unread > 0 && (
                  <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-[#22ff88] text-[#050809] text-[10px] font-bold flex items-center justify-center">
                    {unread}
                  </span>
                )}
              </button>
              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 panel p-3 shadow-2xl z-40">
                  <div className="text-xs font-semibold text-white mb-2">Notifications</div>
                  {notifications.length === 0 ? (
                    <div className="text-xs text-[#64748b] py-4 text-center">No notifications yet.</div>
                  ) : (
                    <div className="space-y-2 max-h-64 overflow-y-auto">
                      {notifications.slice(0, 6).map((n) => (
                        <Link
                          key={n.id}
                          href={n.link || "/"}
                          onClick={() => setNotifOpen(false)}
                          className="block p-2 rounded-lg bg-[#080c11] border border-[#1c2633] hover:border-[#22ff88]/40"
                        >
                          <div className="text-xs font-medium text-white">{n.title}</div>
                          <div className="text-[11px] text-[#8b9bb0] mt-0.5">{n.message}</div>
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">{children}</main>
      </div>
    </div>
  );
}
