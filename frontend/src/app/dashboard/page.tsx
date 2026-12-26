"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Coins,
  Columns2,
  Crown,
  Download,
  RefreshCw,
  Trash2,
  Upload,
} from "lucide-react";
import { DemoBanner } from "@/components/DemoBanner";
import { api, getStoredToken } from "@/lib/api";
import { formatBytes } from "@/lib/styles";
import type { DashboardSummary } from "@/lib/types";

export default function DashboardPage() {
  const router = useRouter();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [billingMsg, setBillingMsg] = useState<string | null>(null);

  async function loadDashboard() {
    try {
      const data = await api.getDashboardSummary();
      setSummary(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load dashboard.");
    }
  }

  useEffect(() => {
    if (!getStoredToken()) {
      router.push("/auth?next=/dashboard");
      return;
    }
    loadDashboard();
  }, [router]);

  async function handleUpgrade() {
    setBillingMsg(null);
    try {
      const res = await api.startCheckout();
      if (res.checkout_url) {
        window.location.href = res.checkout_url;
        return;
      }
      setBillingMsg(res.message);
    } catch (err) {
      setBillingMsg(err instanceof Error ? err.message : "Billing unavailable.");
    }
  }

  async function handleDelete(jobId: string) {
    try {
      await api.deleteJob(jobId);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  }

  async function handleRetry(jobId: string) {
    try {
      await api.retryJob(jobId);
      await loadDashboard();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Retry failed.");
    }
  }

  if (error && !summary) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-16 text-center">
        <div className="glass-card p-8 text-sm text-rose-200">{error}</div>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-16 text-center text-sm text-slate-400">
        Loading dashboard…
      </div>
    );
  }

  const quotaPct = Math.min(
    100,
    Math.round((summary.user.monthly_jobs_used / Math.max(1, summary.plan_limits.monthly_jobs)) * 100)
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white">Welcome back, {summary.user.full_name}</h1>
          <p className="mt-1 text-sm text-slate-400">
            Track conversions, manage processing credits, and upgrade for 4K exports.
          </p>
        </div>
        <Link href="/upload" className="btn-primary">
          <Upload className="h-4 w-4" />
          New Conversion
        </Link>
      </div>

      {summary.is_demo_mode && (
        <div className="mb-6">
          <DemoBanner />
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="glass-card p-5">
          <p className="flex items-center gap-1.5 text-xs text-slate-400">
            <Coins className="h-3.5 w-3.5 text-violet-400" />
            Credits Balance
          </p>
          <p className="mt-2 text-3xl font-extrabold text-white">
            {summary.user.credits_balance}
          </p>
          <p className="mt-1 text-xs text-slate-500">Auto-refunded on failed jobs</p>
        </div>

        <div className="glass-card p-5">
          <p className="text-xs text-slate-400">Monthly Usage</p>
          <p className="mt-2 text-3xl font-extrabold text-white">
            {summary.user.monthly_jobs_used}
            <span className="text-base font-medium text-slate-400">
              {" "}
              / {summary.plan_limits.monthly_jobs}
            </span>
          </p>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-obsidian">
            <div className="h-full bg-brand-gradient" style={{ width: `${quotaPct}%` }} />
          </div>
        </div>

        <div className="glass-card p-5">
          <p className="text-xs text-slate-400">Conversions</p>
          <p className="mt-2 text-3xl font-extrabold text-white">{summary.completed_jobs}</p>
          <p className="mt-1 text-xs text-slate-500">
            {summary.active_jobs} active · {summary.failed_jobs} failed
          </p>
        </div>

        <div className="glass-card flex flex-col justify-between p-5">
          <div>
            <p className="flex items-center gap-1.5 text-xs text-slate-400">
              <Crown className="h-3.5 w-3.5 text-amber-300" />
              Current Plan
            </p>
            <p className="mt-1 text-2xl font-bold capitalize text-white">{summary.user.plan}</p>
          </div>
          {summary.user.plan === "free" ? (
            <button onClick={handleUpgrade} className="btn-primary mt-3 min-h-[38px] w-full py-1.5 text-xs">
              Upgrade to Premium (4K)
            </button>
          ) : (
            <span className="mt-2 text-xs text-emerald-300">4K &amp; Priority Queue unlocked</span>
          )}
        </div>
      </div>

      {billingMsg && (
        <div className="mt-4 rounded-xl border border-violet-400/40 bg-violet-500/10 px-4 py-3 text-xs text-violet-100">
          {billingMsg}
        </div>
      )}

      <div className="mt-8 glass-card overflow-hidden">
        <div className="border-b border-border/70 px-6 py-4">
          <h2 className="text-lg font-semibold text-white">Recent Conversions</h2>
        </div>

        {summary.recent_jobs.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-400">
            No conversions yet.{" "}
            <Link href="/upload" className="text-violet-300 hover:underline">
              Upload your first video
            </Link>
            .
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[700px] text-left text-sm">
              <thead className="border-b border-border/60 bg-obsidian/50 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-5 py-3">Style / Job</th>
                  <th className="px-5 py-3">Resolution</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Size</th>
                  <th className="px-5 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/50">
                {summary.recent_jobs.map((job) => (
                  <tr key={job.id} className="hover:bg-white/[0.02]">
                    <td className="px-5 py-4">
                      <Link
                        href={`/jobs/${job.id}`}
                        className="font-semibold text-white hover:text-violet-300"
                      >
                        {job.style_name}
                      </Link>
                      <p className="text-xs text-slate-500">
                        #{job.id.slice(0, 8)} •{" "}
                        {job.is_demo_mode ? "Demo filter" : job.provider_used.toUpperCase()}
                      </p>
                    </td>
                    <td className="px-5 py-4 text-slate-300">{job.target_resolution}</td>
                    <td className="px-5 py-4">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-medium capitalize ${
                          job.status === "completed"
                            ? "bg-emerald-500/20 text-emerald-300"
                            : job.status === "failed"
                              ? "bg-rose-500/20 text-rose-300"
                              : job.status === "expired"
                                ? "bg-slate-600/30 text-slate-400"
                                : "bg-violet-500/20 text-violet-200"
                        }`}
                      >
                        {job.status} ({job.progress_percent}%)
                      </span>
                    </td>
                    <td className="px-5 py-4 text-slate-300">
                      {job.output_file_size_bytes ? formatBytes(job.output_file_size_bytes) : "—"}
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2">
                        {job.status === "completed" && (
                          <>
                            <Link
                              href={`/compare/${job.id}`}
                              title="Compare"
                              className="rounded-lg border border-border p-2 text-slate-300 hover:border-violet-400/60 hover:text-white"
                            >
                              <Columns2 className="h-4 w-4" />
                            </Link>
                            <Link
                              href={`/download/${job.id}`}
                              title="Download"
                              className="rounded-lg border border-border p-2 text-violet-300 hover:border-violet-400/60 hover:text-white"
                            >
                              <Download className="h-4 w-4" />
                            </Link>
                          </>
                        )}
                        {job.status === "failed" && (
                          <button
                            onClick={() => handleRetry(job.id)}
                            title="Retry"
                            className="rounded-lg border border-border p-2 text-amber-300 hover:border-amber-400/60"
                          >
                            <RefreshCw className="h-4 w-4" />
                          </button>
                        )}
                        <button
                          onClick={() => handleDelete(job.id)}
                          title="Delete"
                          className="rounded-lg border border-border p-2 text-slate-400 hover:border-rose-400/60 hover:text-rose-300"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
