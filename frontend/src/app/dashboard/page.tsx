"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  LoaderCircle,
  LogOut,
  RefreshCw,
  Video,
} from "lucide-react";

import { useAuth } from "@/providers/auth-provider";
import { ApiError } from "@/lib/api";
import { getVideoStatus } from "@/lib/videos";
import { VideoSubmitForm } from "@/components/video-submit-form/VideoSubmitForm";
import { VideoStatusBadge } from "@/components/video-status/VideoStatus";
import type { CreateVideoResponse, VideoStatusResponse } from "@/types/api";

const TERMINAL_STATUSES = ["completed", "failed"];

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading, email, logout } = useAuth();

  const [activeVideo, setActiveVideo] = useState<VideoStatusResponse | null>(
    null,
  );
  const [statusError, setStatusError] = useState("");
  const [isRefreshing, setIsRefreshing] = useState(false);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  const refreshStatus = useCallback(async (videoId: string) => {
    try {
      const response = await getVideoStatus(videoId);
      setActiveVideo(response);
      setStatusError("");
    } catch (error) {
      if (error instanceof ApiError) {
        setStatusError(error.message);
      } else {
        setStatusError("Unable to retrieve video status.");
      }
    }
  }, []);

  // Poll while the video is queued, processing, or retrying.
  useEffect(() => {
    if (!activeVideo || TERMINAL_STATUSES.includes(activeVideo.status)) {
      return;
    }

    const intervalId = window.setInterval(() => {
      void refreshStatus(activeVideo.video_id);
    }, 5000);

    return () => window.clearInterval(intervalId);
  }, [activeVideo?.video_id, activeVideo?.status, refreshStatus]);

  function handleVideoCreated(video: CreateVideoResponse) {
    setStatusError("");
    setActiveVideo({
      video_id: video.video_id,
      status: video.status,
      result: null,
      error: null,
    });
  }

  async function handleManualRefresh() {
    if (!activeVideo) return;

    setIsRefreshing(true);
    await refreshStatus(activeVideo.video_id);
    setIsRefreshing(false);
  }

  async function handleLogout() {
    await logout();
    router.replace("/login");
  }

  if (isLoading || !isAuthenticated) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#080b14] text-white">
        <LoaderCircle className="animate-spin text-violet-400" size={28} />
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-[#080b14] text-white">
      <header className="border-b border-white/10">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
          <div className="flex items-center gap-2 text-xl font-semibold">
            <Video className="text-violet-400" />
            VideoMind
          </div>

          <div className="flex items-center gap-4">
            <span className="hidden text-sm text-gray-400 sm:block">
              {email}
            </span>
            <button
              onClick={handleLogout}
              className="flex items-center gap-2 rounded-lg border border-white/10 px-3 py-2 text-sm text-gray-300 transition hover:bg-white/10"
            >
              <LogOut size={16} />
              <span className="hidden sm:inline">Log out</span>
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto max-w-6xl px-6 py-12">
        <div className="mb-10">
          <p className="text-sm font-medium tracking-wider text-violet-400">
            YOUR WORKSPACE
          </p>
          <h1 className="mt-3 text-3xl font-semibold">Video dashboard</h1>
          <p className="mt-2 text-gray-400">
            Turn YouTube videos into searchable knowledge.
          </p>
        </div>

        <div className="grid gap-8 lg:grid-cols-[1.1fr_0.9fr]">
          <VideoSubmitForm onCreated={handleVideoCreated} />

          <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6 md:p-8">
            <div className="flex items-center justify-between gap-3">
              <h2 className="text-lg font-semibold">Processing status</h2>

              {activeVideo && (
                <button
                  onClick={handleManualRefresh}
                  disabled={isRefreshing}
                  title="Refresh status"
                  className="rounded-lg border border-white/10 p-2 text-gray-400 transition hover:bg-white/10 disabled:opacity-50"
                >
                  <RefreshCw
                    size={16}
                    className={isRefreshing ? "animate-spin" : ""}
                  />
                </button>
              )}
            </div>

            {!activeVideo ? (
              <div className="mt-8 rounded-xl border border-dashed border-white/10 px-5 py-10 text-center">
                <Video size={30} className="mx-auto text-gray-600" />
                <p className="mt-4 text-sm text-gray-400">
                  No video submitted in this session yet.
                </p>
                <p className="mt-1 text-xs text-gray-600">
                  Submit a YouTube URL to see its processing status here.
                </p>
              </div>
            ) : (
              <div className="mt-6 space-y-5">
                <div>
                  <p className="text-xs text-gray-500">Video ID</p>
                  <p className="mt-1 break-all font-mono text-sm text-gray-300">
                    {activeVideo.video_id}
                  </p>
                </div>

                <div>
                  <p className="mb-2 text-xs text-gray-500">Current status</p>
                  <VideoStatusBadge status={activeVideo.status} />
                </div>

                {statusError && (
                  <div
                    role="alert"
                    className="flex gap-2 rounded-lg bg-red-500/10 p-3 text-sm text-red-400"
                  >
                    <AlertCircle size={17} className="mt-0.5 shrink-0" />
                    {statusError}
                  </div>
                )}

                {activeVideo.status === "failed" && activeVideo.error && (
                  <div className="rounded-lg bg-red-500/10 p-4">
                    <p className="text-sm font-medium text-red-400">
                      Processing error
                    </p>
                    <p className="mt-2 break-words text-sm text-gray-300">
                      {activeVideo.error}
                    </p>
                  </div>
                )}

                {activeVideo.status === "completed" && (
                  <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-4">
                    <p className="text-sm font-medium text-emerald-400">
                      Processing completed
                    </p>
                    <p className="mt-1 text-sm text-gray-400">
                      Your video is ready. The result returned by the backend is
                      shown below.
                    </p>
                  </div>
                )}

                {activeVideo.result && (
                  <div>
                    <p className="mb-2 text-sm font-medium text-gray-300">
                      Processing result
                    </p>
                    <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words rounded-lg border border-white/10 bg-[#080b14] p-4 text-xs leading-6 text-gray-300">
                      {JSON.stringify(activeVideo.result, null, 2)}
                    </pre>
                  </div>
                )}

                {!TERMINAL_STATUSES.includes(activeVideo.status) && (
                  <p className="text-xs text-gray-500">
                    Status refreshes automatically every 5 seconds.
                  </p>
                )}
              </div>
            )}
          </section>
        </div>
      </div>
    </main>
  );
}
