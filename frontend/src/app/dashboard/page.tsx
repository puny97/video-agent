"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { LoaderCircle, LogOut, Video } from "lucide-react";

import { useAuth } from "@/providers/auth-provider";

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, isLoading, email, logout } = useAuth();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [isLoading, isAuthenticated, router]);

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
      <header className="flex items-center justify-between border-b border-white/10 px-6 py-5 md:px-12">
        <div className="flex items-center gap-2 text-xl font-semibold">
          <Video className="text-violet-400" />
          VideoMind
        </div>

        <button
          onClick={handleLogout}
          className="flex items-center gap-2 rounded-lg border border-white/10 px-4 py-2 text-sm text-gray-300 transition hover:bg-white/10"
        >
          <LogOut size={16} />
          Log out
        </button>
      </header>

      <section className="mx-auto max-w-5xl px-6 py-16">
        <p className="text-sm text-violet-400">YOUR WORKSPACE</p>
        <h1 className="mt-3 text-3xl font-semibold">Welcome to VideoMind</h1>
        <p className="mt-3 text-gray-400">
          Logged in as {email ?? "your account"}.
        </p>

        <div className="mt-10 rounded-2xl border border-white/10 bg-white/[0.04] p-8">
          <Video size={32} className="text-violet-400" />
          <h2 className="mt-5 text-xl font-semibold">
            Your video workspace is ready
          </h2>
          <p className="mt-2 text-sm text-gray-400">
            We'll add YouTube processing, summaries, transcripts, and AI chat
            here in the next phase.
          </p>
        </div>
      </section>
    </main>
  );
}
