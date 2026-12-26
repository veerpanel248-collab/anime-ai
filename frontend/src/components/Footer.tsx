import Link from "next/link";
import { Sparkles } from "lucide-react";

export function Footer() {
  return (
    <footer className="mt-20 border-t border-border/60 bg-obsidian/60">
      <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 py-8 text-xs text-slate-400 sm:flex-row sm:px-6 lg:px-8">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-violet-400" />
          <span className="font-semibold text-slate-200">Anime AI</span>
          <span>— Video to Anime Converter</span>
        </div>
        <div className="flex flex-wrap items-center justify-center gap-5">
          <Link href="/upload" className="hover:text-violet-300">
            Upload
          </Link>
          <Link href="/styles" className="hover:text-violet-300">
            10 Anime Styles
          </Link>
          <Link href="/dashboard" className="hover:text-violet-300">
            Dashboard
          </Link>
          <Link href="/auth" className="hover:text-violet-300">
            Account
          </Link>
        </div>
        <p className="text-slate-500">Server-side AI keys • Automatic retention cleanup</p>
      </div>
    </footer>
  );
}
