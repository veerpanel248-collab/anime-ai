import { Clock, Film, HardDrive, Volume2, VolumeX } from "lucide-react";
import { formatBytes, formatDuration } from "@/lib/styles";

interface VideoMetaCardProps {
  duration: number;
  width: number;
  height: number;
  sizeBytes: number;
  fps?: number;
  hasAudio?: boolean;
}

export function VideoMetaCard({
  duration,
  width,
  height,
  sizeBytes,
  fps,
  hasAudio,
}: VideoMetaCardProps) {
  const stats = [
    { icon: Clock, label: "Duration", value: formatDuration(duration) },
    {
      icon: Film,
      label: "Resolution",
      value: `${width} × ${height}${fps ? ` · ${Math.round(fps)} fps` : ""}`,
    },
    { icon: HardDrive, label: "File Size", value: formatBytes(sizeBytes) },
    ...(hasAudio !== undefined
      ? [
          {
            icon: hasAudio ? Volume2 : VolumeX,
            label: "Audio",
            value: hasAudio ? "Original detected" : "No audio track",
          },
        ]
      : []),
  ];

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {stats.map((s) => (
        <div
          key={s.label}
          className="rounded-xl border border-border/80 bg-obsidian/60 px-3.5 py-3"
        >
          <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
            <s.icon className="h-3.5 w-3.5 text-violet-400" />
            <span>{s.label}</span>
          </div>
          <p className="mt-1 truncate text-sm font-semibold text-white">{s.value}</p>
        </div>
      ))}
    </div>
  );
}
