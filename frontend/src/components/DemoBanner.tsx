import { AlertTriangle } from "lucide-react";

export function DemoBanner({ message }: { message?: string | null }) {
  return (
    <div className="rounded-2xl border border-amber-400/35 bg-amber-500/10 px-4 py-3 text-sm text-amber-200">
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-300" />
        <div>
          <p className="font-semibold text-amber-100">Demo Mode Active — Not Real AI Conversion</p>
          <p className="mt-0.5 text-xs leading-relaxed text-amber-200/90">
            {message ||
              "No AI video-to-video API key (FAL_KEY or REPLICATE_API_TOKEN) is configured on the backend. Outputs use clearly watermarked FFmpeg preview filters so demo runs are never misrepresented as AI-generated anime."}
          </p>
        </div>
      </div>
    </div>
  );
}
