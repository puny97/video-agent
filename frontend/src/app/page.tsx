import Link from "next/link";
import {
  ArrowRight,
  FileText,
  MessageSquare,
  PlayCircle,
  Sparkles,
} from "lucide-react";

const features = [
  {
    icon: PlayCircle,
    title: "Video understanding",
    description: "Turn YouTube videos into searchable, useful knowledge.",
  },
  {
    icon: FileText,
    title: "AI summaries",
    description: "Get concise summaries without watching the entire video.",
  },
  {
    icon: MessageSquare,
    title: "Ask questions",
    description:
      "Chat with your video and get answers grounded in its transcript.",
  },
];

export default function HomePage() {
  return (
    <main className="min-h-screen bg-[#09090b] text-white">
      <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
        <Link
          href="/"
          className="flex items-center gap-2 text-xl font-semibold"
        >
          <Sparkles className="h-6 w-6 text-violet-400" />
          VideoMind
        </Link>

        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="rounded-lg px-4 py-2 text-sm text-zinc-300 hover:text-white"
          >
            Log in
          </Link>

          <Link
            href="/register"
            className="rounded-lg bg-violet-600 px-4 py-2 text-sm font-medium hover:bg-violet-500"
          >
            Get started
          </Link>
        </div>
      </nav>

      <section className="mx-auto flex max-w-7xl flex-col items-center px-6 pb-24 pt-24 text-center">
        <div className="mb-6 flex items-center gap-2 rounded-full border border-violet-500/30 bg-violet-500/10 px-4 py-2 text-sm text-violet-300">
          <Sparkles className="h-4 w-4" />
          Your personal AI video assistant
        </div>

        <h1 className="max-w-4xl text-5xl font-bold tracking-tight sm:text-7xl">
          Understand any video.
          <span className="block text-violet-400">Just ask.</span>
        </h1>

        <p className="mt-6 max-w-2xl text-lg leading-8 text-zinc-400">
          Convert YouTube videos into summaries, searchable transcripts, and
          interactive AI conversations. Spend less time searching and more time
          learning.
        </p>

        <div className="mt-10 flex flex-wrap justify-center gap-4">
          <Link
            href="/register"
            className="flex items-center gap-2 rounded-xl bg-violet-600 px-6 py-3 font-medium hover:bg-violet-500"
          >
            Start for free
            <ArrowRight className="h-4 w-4" />
          </Link>

          <Link
            href="/login"
            className="rounded-xl border border-zinc-700 px-6 py-3 font-medium text-zinc-200 hover:bg-zinc-800"
          >
            Sign in
          </Link>
        </div>
      </section>

      <section className="mx-auto grid max-w-7xl gap-5 px-6 pb-24 md:grid-cols-3">
        {features.map((feature) => {
          const Icon = feature.icon;

          return (
            <div
              key={feature.title}
              className="rounded-2xl border border-zinc-800 bg-zinc-900/60 p-7"
            >
              <div className="mb-5 inline-flex rounded-xl bg-violet-500/10 p-3 text-violet-400">
                <Icon className="h-6 w-6" />
              </div>

              <h2 className="text-lg font-semibold">{feature.title}</h2>

              <p className="mt-3 leading-7 text-zinc-400">
                {feature.description}
              </p>
            </div>
          );
        })}
      </section>

      <footer className="border-t border-zinc-800 px-6 py-6 text-center text-sm text-zinc-500">
        VideoMind — Learn smarter with AI.
      </footer>
    </main>
  );
}
