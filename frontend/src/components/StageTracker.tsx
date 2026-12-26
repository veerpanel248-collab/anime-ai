import { CheckCircle2, Circle, Loader2 } from "lucide-react";
import { PROCESSING_STAGES } from "@/lib/styles";

interface StageTrackerProps {
  currentStage: number;
  status: "queued" | "processing" | "completed" | "failed" | "expired";
}

export function StageTracker({ currentStage, status }: StageTrackerProps) {
  return (
    <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
      {PROCESSING_STAGES.map((stage) => {
        const isDone = status === "completed" || stage.index < currentStage;
        const isCurrent =
          status !== "completed" &&
          status !== "failed" &&
          status !== "expired" &&
          stage.index === currentStage;
        const isFailedHere = status === "failed" && stage.index === currentStage;

        return (
          <div
            key={stage.key}
            className={`flex items-center gap-3 rounded-xl border px-3.5 py-3 text-sm transition ${
              isDone
                ? "border-emerald-500/35 bg-emerald-500/10 text-emerald-100"
                : isCurrent
                  ? "border-violet-400/60 bg-violet-500/15 text-white shadow-glow"
                  : isFailedHere
                    ? "border-rose-500/50 bg-rose-500/10 text-rose-100"
                    : "border-border/70 bg-obsidian/50 text-slate-400"
            }`}
          >
            {isDone ? (
              <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-400" />
            ) : isCurrent ? (
              <Loader2 className="h-5 w-5 shrink-0 animate-spin text-violet-300" />
            ) : (
              <Circle
                className={`h-5 w-5 shrink-0 ${
                  isFailedHere ? "text-rose-400" : "text-slate-600"
                }`}
              />
            )}
            <div className="min-w-0">
              <p className="text-[11px] uppercase tracking-wider opacity-70">
                Stage {stage.index}/9
              </p>
              <p className="truncate font-medium">{stage.label}</p>
            </div>
          </div>
        );
      })}
    </div>
  );
}
