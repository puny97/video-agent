"use client";

import {
  CheckCircle2,
  CircleAlert,
  Clock3,
  LoaderCircle,
  RefreshCw,
} from "lucide-react";

import type { VideoStatus } from "@/types/api";

interface VideoStatusProps {
  status: VideoStatus;
}

const statusConfig: Record<
  VideoStatus,
  {
    label: string;
    description: string;
    className: string;
    icon: React.ElementType;
  }
> = {
  queued: {
    label: "Queued",
    description: "Waiting for a worker to start processing.",
    className: "text-amber-400 bg-amber-400/10",
    icon: Clock3,
  },
  processing: {
    label: "Processing",
    description: "Your video is being processed.",
    className: "text-blue-400 bg-blue-400/10",
    icon: LoaderCircle,
  },
  retrying: {
    label: "Retrying",
    description: "A temporary issue occurred. Processing will retry.",
    className: "text-orange-400 bg-orange-400/10",
    icon: RefreshCw,
  },
  completed: {
    label: "Completed",
    description: "Your video has been processed successfully.",
    className: "text-emerald-400 bg-emerald-400/10",
    icon: CheckCircle2,
  },
  failed: {
    label: "Failed",
    description: "We couldn't process this video.",
    className: "text-red-400 bg-red-400/10",
    icon: CircleAlert,
  },
};

export function VideoStatusBadge({ status }: VideoStatusProps) {
  const config = statusConfig[status];
  const Icon = config.icon;

  return (
    <div className="flex items-center gap-3">
      <span
        className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-medium ${config.className}`}
      >
        <Icon
          size={14}
          className={
            status === "processing" || status === "retrying"
              ? "animate-spin"
              : ""
          }
        />
        {config.label}
      </span>
      <span className="text-xs text-gray-500">{config.description}</span>
    </div>
  );
}
