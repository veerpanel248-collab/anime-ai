"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Menu, Sparkles, Upload, X, LogOut, LayoutDashboard } from "lucide-react";
import { api, getStoredToken } from "@/lib/api";
import type { User } from "@/lib/types";

const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/upload", label: "Upload" },
  { href: "/styles", label: "Styles" },
  { href: "/dashboard", label: "Dashboard" },
];

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      return;
    }
    api
      .me()
      .then(setUser)
      .catch(() => setUser(null));
  }, [pathname]);

  async function handleLogout() {
    await api.logout();
    setUser(null);
    setOpen(false);
    router.push("/");
  }

  return (
    <header className="sticky top-0 z-40 border-b border-border/70 bg-obsidian/80 backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-gradient shadow-glow">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <span className="text-lg font-bold tracking-tight">
            Anime <span className="bg-brand-gradient bg-clip-text text-transparent">AI</span>
          </span>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          {NAV_LINKS.map((item) => {
            const active =
              item.href === "/" ? pathname === "/" : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded-lg px-3.5 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-violet-500/15 text-violet-300"
                    : "text-slate-300 hover:bg-white/5 hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2.5 md:flex">
          {user ? (
            <>
              <Link
                href="/dashboard"
                className="flex items-center gap-2 rounded-xl border border-border bg-surface px-3 py-2 text-xs font-medium text-slate-200 hover:border-violet-400/50"
              >
                <LayoutDashboard className="h-3.5 w-3.5 text-violet-400" />
                <span>{user.credits_balance} credits</span>
                <span className="rounded-md bg-violet-500/20 px-1.5 py-0.5 text-[10px] uppercase text-violet-300">
                  {user.plan}
                </span>
              </Link>
              <button
                onClick={handleLogout}
                className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-border px-3 text-xs text-slate-300 hover:border-rose-400/50 hover:text-rose-300"
              >
                <LogOut className="h-3.5 w-3.5" />
                Sign out
              </button>
            </>
          ) : (
            <Link href="/auth" className="btn-secondary min-h-[38px] px-4 py-1.5 text-xs">
              Sign In
            </Link>
          )}
          <Link href="/upload" className="btn-primary min-h-[38px] px-4 py-1.5 text-xs">
            <Upload className="h-3.5 w-3.5" />
            Convert Video
          </Link>
        </div>

        <button
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle menu"
          className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border text-slate-200 md:hidden"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-border/70 bg-surface/95 px-4 py-4 md:hidden">
          <div className="flex flex-col gap-1.5">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className="rounded-xl px-4 py-3 text-sm font-medium text-slate-200 hover:bg-white/5"
              >
                {item.label}
              </Link>
            ))}
            <div className="mt-2 flex flex-col gap-2 border-t border-border pt-3">
              {user ? (
                <>
                  <div className="flex items-center justify-between px-2 text-xs text-slate-300">
                    <span>{user.email}</span>
                    <span className="text-violet-300">{user.credits_balance} credits</span>
                  </div>
                  <button onClick={handleLogout} className="btn-secondary w-full">
                    <LogOut className="h-4 w-4" />
                    Sign out
                  </button>
                </>
              ) : (
                <Link href="/auth" onClick={() => setOpen(false)} className="btn-secondary w-full">
                  Sign In / Register
                </Link>
              )}
              <Link href="/upload" onClick={() => setOpen(false)} className="btn-primary w-full">
                <Upload className="h-4 w-4" />
                Upload & Convert
              </Link>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
