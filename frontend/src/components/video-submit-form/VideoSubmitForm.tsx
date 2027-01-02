"use client";

import { useState, type FormEvent } from "react";
import { LoaderCircle, Play, PlayCircle } from "lucide-react";

import { ApiError } from "@/lib/api";
import { createVideo } from "@/lib/videos";
import type { CreateVideoResponse } from "@/types/api";

interface VideoSubmitFormProps {
  onCreated: (video: CreateVideoResponse) => void;
}

export function VideoSubmitForm({ onCreated }: VideoSubmitFormProps) {
  const [source, setSource] = useState("");
  const [language, setLanguage] = useState("english");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    const trimmedSource = source.trim();

    if (!trimmedSource) {
      setError("Please enter a YouTube URL.");
      return;
    }

    setIsSubmitting(true);

    try {
      const response = await createVideo({
        source: trimmedSource,
        language,
      });

      onCreated(response);
      setSource("");
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to submit the video. Please try again.",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <section className="rounded-2xl border border-white/10 bg-white/[0.04] p-6 md:p-8">
      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-red-500/10 p-3 text-red-400">
          <PlayCircle size={24} />
        </div>
        <div>
          <h2 className="text-lg font-semibold">Process a YouTube video</h2>
          <p className="mt-1 text-sm text-gray-400">
            Paste a public YouTube video URL to get started.
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="mt-6 space-y-5">
        <div>
          <label
            htmlFor="video-url"
            className="mb-2 block text-sm text-gray-300"
          >
            YouTube URL
          </label>
          <input
            id="video-url"
            type="url"
            required
            value={source}
            onChange={(event) => setSource(event.target.value)}
            placeholder="https://www.youtube.com/watch?v=..."
            className="w-full rounded-lg border border-white/10 bg-[#111827] px-4 py-3 text-sm outline-none transition placeholder:text-gray-600 focus:border-violet-500"
          />
        </div>

        <div>
          <label
            htmlFor="language"
            className="mb-2 block text-sm text-gray-300"
          >
            Video language
          </label>
          <select
            id="language"
            value={language}
            onChange={(event) => setLanguage(event.target.value)}
            className="w-full rounded-lg border border-white/10 bg-[#111827] px-4 py-3 text-sm outline-none focus:border-violet-500"
          >
            <option value="english">English</option>
            <option value="hindi">Hindi</option>
          </select>
          <p className="mt-2 text-xs text-gray-500">
            Select the language spoken in the video.
          </p>
        </div>

        {error && (
          <p
            role="alert"
            className="rounded-lg bg-red-500/10 p-3 text-sm text-red-400"
          >
            {error}
          </p>
        )}

        <button
          type="submit"
          disabled={isSubmitting}
          className="flex items-center justify-center gap-2 rounded-lg bg-violet-600 px-5 py-3 text-sm font-medium transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting ? (
            <>
              <LoaderCircle size={17} className="animate-spin" />
              Submitting...
            </>
          ) : (
            <>
              <Play size={17} />
              Process video
            </>
          )}
        </button>
      </form>
    </section>
  );
}
