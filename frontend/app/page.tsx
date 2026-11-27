"use client";

import { useState } from "react";

interface PipelineStep {
  id: string;
  label: string;
  icon: string;
}

const STEPS: PipelineStep[] = [
  { id: "router", label: "Routing & Strategy", icon: "🧭" },
  { id: "research", label: "Web Research", icon: "🔍" },
  { id: "orchestrator", label: "Outline & Planning", icon: "📋" },
  { id: "worker", label: "Parallel Drafting", icon: "✍️" },
  { id: "reducer", label: "Images & Assembly", icon: "🖼️" },
];

export default function BlogApp() {
  const [topic, setTopic] = useState("");
  const [blog, setBlog] = useState("");
  const [status, setStatus] = useState("");
  const [loading, setLoading] = useState(false);
  const [activeStep, setActiveStep] = useState<string | null>(null);
  const [completedSteps, setCompletedSteps] = useState<string[]>([]);
  const [showRaw, setShowRaw] = useState(false);
  const [copied, setCopied] = useState(false);

  function handleEvent(rawEvent: string) {
    const lines = rawEvent.split(/\r?\n/).map(l => l.trim()).filter(Boolean);
    const eventType = lines.find(line => line.startsWith("event:"))?.slice(6).trim() ?? "message";
    const dataLine = lines.find(line => line.startsWith("data:"));

    if (!dataLine) return;

    try {
      const data = JSON.parse(dataLine.slice(5).trim());

      if (eventType === "progress") {
        if (data.message) setStatus(data.message);
        if (data.node) {
          setActiveStep(data.node);
          setCompletedSteps(prev => (prev.includes(data.node) ? prev : [...prev, data.node]));
        }
      } else if (eventType === "complete") {
        setBlog(data.blog || "");
        setStatus("Blog generation complete!");
        setActiveStep(null);
        setCompletedSteps(STEPS.map(s => s.id));
      } else if (eventType === "error") {
        setStatus(`Error: ${data.message}`);
        setActiveStep(null);
      }
    } catch {
      // Ignore heartbeat/ping
    }
  }

  async function generateBlog() {
    if (!topic.trim()) return;

    setLoading(true);
    setBlog("");
    setStatus("Initiating agent graph...");
    setActiveStep("router");
    setCompletedSteps([]);

    try {
      const response = await fetch("http://localhost:8000/api/blog/generate", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "text/event-stream",
        },
        body: JSON.stringify({ topic }),
      });

      if (!response.ok || !response.body) {
        throw new Error(`Server returned HTTP ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();

        if (done) {
          if (buffer.trim()) handleEvent(buffer);
          break;
        }

        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split(/\r?\n\r?\n/);
        buffer = events.pop() ?? "";

        for (const ev of events) {
          if (ev.trim()) handleEvent(ev);
        }
      }
    } catch (err) {
      setStatus(err instanceof Error ? err.message : "Generation failed");
    } finally {
      setLoading(false);
    }
  }

  function copyToClipboard() {
    if (!blog) return;
    navigator.clipboard.writeText(blog);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  function downloadMarkdown() {
    if (!blog) return;
    const blob = new Blob([blog], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${topic.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 30) || "blog"}.md`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="min-h-screen bg-neutral-950 text-neutral-100 antialiased selection:bg-neutral-800 selection:text-white">
      <div className="mx-auto max-w-4xl px-6 py-12">
        {/* Header */}
        <header className="mb-10 text-center sm:text-left">
          <div className="inline-flex items-center gap-2 rounded-full border border-neutral-800 bg-neutral-900/60 px-3 py-1 text-xs text-neutral-400 mb-3">
            <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
            LangGraph Multi-Agent Engine
          </div>
          <h1 className="text-4xl font-extrabold tracking-tight text-white">
            AI Blog Writer
          </h1>
          <p className="mt-2 text-sm text-neutral-400">
            Routing, research, parallel section synthesis, and automated image layout.
          </p>
        </header>

        {/* Input Card */}
        <div className="rounded-2xl border border-neutral-800 bg-neutral-900/40 p-5 shadow-2xl backdrop-blur-xl">
          <textarea
            value={topic}
            onChange={e => setTopic(e.target.value)}
            disabled={loading}
            rows={3}
            placeholder="Enter a topic (e.g., Deep Dive into Postgres Vector Indexing, The Future of WebAssembly in 2026)..."
            className="w-full resize-none rounded-xl border border-neutral-800 bg-neutral-950/70 p-4 text-sm text-neutral-100 placeholder-neutral-500 focus:border-neutral-600 focus:outline-none focus:ring-1 focus:ring-neutral-600 transition"
          />

          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <span className="text-xs text-neutral-500">
              {topic.length > 0 ? `${topic.length} characters` : "Minimum 3 characters"}
            </span>

            <button
              onClick={generateBlog}
              disabled={loading || topic.trim().length < 3}
              className="inline-flex items-center gap-2 rounded-xl bg-white px-5 py-2.5 text-sm font-semibold text-neutral-950 hover:bg-neutral-200 disabled:opacity-40 transition cursor-pointer"
            >
              {loading ? (
                <>
                  <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                  </svg>
                  Writing Blog...
                </>
              ) : (
                "Generate Blog"
              )}
            </button>
          </div>
        </div>

        {/* Pipeline Progress */}
        {(loading || status) && (
          <div className="mt-8 rounded-2xl border border-neutral-800/80 bg-neutral-900/30 p-5">
            <div className="flex items-center justify-between mb-4">
              <span className="text-xs font-medium uppercase tracking-wider text-neutral-400">
                Agent Pipeline
              </span>
              <span className="text-xs text-neutral-400 font-mono truncate max-w-xs">
                {status}
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
              {STEPS.map(step => {
                const isCompleted = completedSteps.includes(step.id);
                const isActive = activeStep === step.id;

                return (
                  <div
                    key={step.id}
                    className={`flex flex-col items-center justify-center rounded-xl p-3 border text-center transition ${
                      isActive
                        ? "border-emerald-500/50 bg-emerald-500/10 text-emerald-300 ring-1 ring-emerald-500/30"
                        : isCompleted
                        ? "border-neutral-800 bg-neutral-900/60 text-neutral-300"
                        : "border-neutral-900 bg-neutral-950/40 text-neutral-600"
                    }`}
                  >
                    <span className="text-lg mb-1">{step.icon}</span>
                    <span className="text-[11px] font-medium leading-tight">
                      {step.label}
                    </span>
                    {isActive && (
                      <span className="mt-1.5 h-1 w-6 rounded-full bg-emerald-500 animate-pulse" />
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Output Section */}
        {blog && (
          <section className="mt-10">
            <div className="flex items-center justify-between border-b border-neutral-800 pb-4 mb-6">
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setShowRaw(false)}
                  className={`text-xs font-medium px-3 py-1.5 rounded-lg transition ${
                    !showRaw
                      ? "bg-neutral-800 text-white"
                      : "text-neutral-400 hover:text-white"
                  }`}
                >
                  Formatted Preview
                </button>
                <button
                  onClick={() => setShowRaw(true)}
                  className={`text-xs font-medium px-3 py-1.5 rounded-lg transition ${
                    showRaw
                      ? "bg-neutral-800 text-white"
                      : "text-neutral-400 hover:text-white"
                  }`}
                >
                  Raw Markdown
                </button>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={copyToClipboard}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-neutral-800 bg-neutral-900/80 px-3 py-1.5 text-xs font-medium text-neutral-300 hover:bg-neutral-800 hover:text-white transition"
                >
                  {copied ? "✓ Copied" : "Copy Markdown"}
                </button>
                <button
                  onClick={downloadMarkdown}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-neutral-800 bg-neutral-900/80 px-3 py-1.5 text-xs font-medium text-neutral-300 hover:bg-neutral-800 hover:text-white transition"
                >
                  Download .md
                </button>
              </div>
            </div>

            {showRaw ? (
              <pre className="overflow-x-auto rounded-2xl border border-neutral-800 bg-neutral-900/40 p-6 font-mono text-xs text-neutral-300 whitespace-pre-wrap leading-relaxed">
                {blog}
              </pre>
            ) : (
              <article className="rounded-2xl border border-neutral-800 bg-neutral-900/30 p-8 shadow-2xl leading-relaxed whitespace-pre-wrap font-sans text-neutral-200">
                {blog}
              </article>
            )}
          </section>
        )}
      </div>
    </div>
  );
}
