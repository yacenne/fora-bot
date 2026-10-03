"use client";

import { useState, useEffect, useRef } from "react";

interface Task {
  id: number;
  title: string;
  goal: string;
  bullets: string[];
  target_words: number;
  tags?: string[];
  requires_research?: boolean;
  requires_citations?: boolean;
  requires_code?: boolean;
}

interface Plan {
  blog_title: string;
  audience: string;
  tone: string;
  blog_kind: string;
  constraints?: string[];
  tasks: Task[];
}

interface EvidenceItem {
  title: string;
  url: string;
  published_at?: string;
  snippet?: string;
  source?: string;
}

interface ImageSpec {
  placeholder: string;
  filename: string;
  alt: string;
  caption: string;
  prompt: string;
  size?: string;
  quality?: string;
}

interface PastBlog {
  filename: string;
  title: string;
  snippet: string;
  size_bytes: number;
  modified_at: string;
}

interface NodeSummary {
  node?: string;
  mode?: string;
  needs_research?: boolean;
  queries?: string[];
  evidence_count?: number;
  tasks_count?: number;
  sections_done?: number;
  images_count?: number;
  timestamp?: string;
}

const NODES = ["router", "research", "orchestrator", "worker", "reducer"];

export default function BlogWriterPage() {
  const [topic, setTopic] = useState("");
  const [asOf, setAsOf] = useState(() => new Date().toISOString().slice(0, 10));
  const [generating, setGenerating] = useState(false);
  const [activeTab, setActiveTab] = useState<"plan" | "evidence" | "preview" | "images" | "logs">("preview");
  const [currentNode, setCurrentNode] = useState<string | null>(null);
  const [summary, setSummary] = useState<NodeSummary | null>(null);
  const [logs, setLogs] = useState<string[]>([]);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [evidence, setEvidence] = useState<EvidenceItem[]>([]);
  const [imageSpecs, setImageSpecs] = useState<ImageSpec[]>([]);
  const [finalMd, setFinalMd] = useState("");
  const [blogTitle, setBlogTitle] = useState("");
  const [filename, setFilename] = useState("");
  const [pastBlogs, setPastBlogs] = useState<PastBlog[]>([]);
  const [rawPreview, setRawPreview] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const logsEndRef = useRef<HTMLDivElement>(null);

  // Load past blogs on mount
  useEffect(() => {
    fetchPastBlogs();
  }, []);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  const fetchPastBlogs = async () => {
    try {
      const res = await fetch("/api/blogs");
      if (res.ok) {
        const data = await res.json();
        setPastBlogs(data.blogs || []);
      }
    } catch {
      // Backend not yet ready or offline
    }
  };

  const addLog = (msg: string) => {
    const time = new Date().toLocaleTimeString();
    setLogs((prev) => [...prev, `[${time}] ${msg}`]);
  };

  const handleGenerate = async () => {
    if (!topic.trim()) return;
    setGenerating(true);
    setErrorMsg(null);
    setCurrentNode("router");
    setSummary(null);
    setPlan(null);
    setEvidence([]);
    setImageSpecs([]);
    setFinalMd("");
    setLogs([]);
    addLog(`Starting blog generator for topic: "${topic.trim()}"`);

    try {
      const res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic: topic.trim(), as_of: asOf }),
      });

      if (!res.ok) {
        throw new Error(`Server returned ${res.status}: ${res.statusText}`);
      }

      if (!res.body) throw new Error("No response stream available");

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";

        for (const evt of events) {
          if (!evt.trim()) continue;
          const lines = evt.split("\n");
          let eventType = "message";
          let dataStr = "";

          for (const line of lines) {
            if (line.startsWith("event: ")) {
              eventType = line.slice(7).trim();
            } else if (line.startsWith("data: ")) {
              dataStr = line.slice(6).trim();
            }
          }

          if (!dataStr) continue;

          try {
            const data = JSON.parse(dataStr);

            if (eventType === "update") {
              if (data.node) {
                setCurrentNode(data.node);
                addLog(`Node completed: ${data.node}`);
              }
              if (data.summary) {
                setSummary(data.summary);
              }
            } else if (eventType === "final") {
              setCurrentNode("done");
              setPlan(data.plan || null);
              setEvidence(data.evidence || []);
              setImageSpecs(data.image_specs || []);
              setFinalMd(data.final || "");
              setBlogTitle(data.title || "Technical Blog");
              setFilename(data.filename || "blog.md");
              setActiveTab("preview");
              addLog("Blog generated successfully!");
              fetchPastBlogs();
            } else if (eventType === "error") {
              setErrorMsg(data.message || "An error occurred");
              addLog(`Error: ${data.message}`);
            }
          } catch (e) {
            console.error("Failed to parse SSE event:", e, dataStr);
          }
        }
      }
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to generate blog");
      addLog(`Failed: ${err.message}`);
    } finally {
      setGenerating(false);
    }
  };

  const loadPastBlog = async (fname: string) => {
    try {
      addLog(`Loading blog file: ${fname}`);
      const res = await fetch(`/api/blogs/${fname}`);
      if (res.ok) {
        const data = await res.json();
        setFinalMd(data.content);
        setBlogTitle(data.title);
        setFilename(data.filename);
        setPlan(null);
        setEvidence([]);
        setImageSpecs([]);
        setCurrentNode("done");
        setActiveTab("preview");
      }
    } catch (err: any) {
      setErrorMsg(`Failed to load blog: ${err.message}`);
    }
  };

  // Minimal Markdown renderer that supports images, headers, code, and links
  const renderMarkdown = (md: string) => {
    if (!md) return null;

    const lines = md.split("\n");
    const elements: React.ReactNode[] = [];
    let inCodeBlock = false;
    let codeContent: string[] = [];
    let codeLang = "";

    lines.forEach((line, idx) => {
      // Code blocks
      if (line.trim().startsWith("```")) {
        if (inCodeBlock) {
          elements.push(
            <div key={`code-${idx}`} className="my-4 rounded-lg bg-zinc-900 border border-zinc-800 overflow-hidden font-mono text-sm">
              <div className="bg-zinc-800/60 px-4 py-1.5 text-xs text-zinc-400 flex justify-between items-center border-b border-zinc-800">
                <span>{codeLang || "code"}</span>
                <button
                  onClick={() => navigator.clipboard.writeText(codeContent.join("\n"))}
                  className="hover:text-zinc-200 text-xs px-2 py-0.5 rounded bg-zinc-700/50"
                >
                  Copy
                </button>
              </div>
              <pre className="p-4 text-emerald-400 overflow-x-auto leading-relaxed">{codeContent.join("\n")}</pre>
            </div>
          );
          codeContent = [];
          inCodeBlock = false;
        } else {
          inCodeBlock = true;
          codeLang = line.trim().slice(3).trim();
        }
        return;
      }

      if (inCodeBlock) {
        codeContent.push(line);
        return;
      }

      // Images: ![alt](src)
      const imgMatch = line.match(/^!\[(.*?)\]\((.*?)\)/);
      if (imgMatch) {
        const alt = imgMatch[1];
        let src = imgMatch[2];
        if (src.startsWith("images/")) {
          src = `/api/${src}`;
        }
        elements.push(
          <figure key={`img-${idx}`} className="my-6 rounded-xl overflow-hidden border border-zinc-800 bg-zinc-900/50 p-2">
            <img src={src} alt={alt} className="w-full max-h-[480px] object-contain rounded-lg mx-auto" />
            {alt && <figcaption className="text-center text-xs text-zinc-400 mt-2 italic">{alt}</figcaption>}
          </figure>
        );
        return;
      }

      // Headings
      if (line.startsWith("# ")) {
        elements.push(<h1 key={idx} className="text-3xl font-extrabold text-white mt-8 mb-4 border-b border-zinc-800 pb-3">{line.slice(2)}</h1>);
      } else if (line.startsWith("## ")) {
        elements.push(<h2 key={idx} className="text-2xl font-bold text-zinc-100 mt-8 mb-3 flex items-center gap-2">{line.slice(3)}</h2>);
      } else if (line.startsWith("### ")) {
        elements.push(<h3 key={idx} className="text-lg font-semibold text-zinc-200 mt-5 mb-2">{line.slice(4)}</h3>);
      } else if (line.startsWith("> ")) {
        elements.push(<blockquote key={idx} className="border-l-4 border-indigo-500 bg-indigo-950/20 px-4 py-2 my-3 rounded-r text-zinc-300 italic">{line.slice(2)}</blockquote>);
      } else if (line.trim().startsWith("- ") || line.trim().startsWith("* ")) {
        elements.push(<li key={idx} className="ml-6 list-disc my-1 text-zinc-300 leading-relaxed">{formatInline(line.trim().slice(2))}</li>);
      } else if (line.trim().length === 0) {
        elements.push(<div key={idx} className="h-2" />);
      } else {
        elements.push(<p key={idx} className="my-2.5 text-zinc-300 leading-relaxed">{formatInline(line)}</p>);
      }
    });

    return <div className="space-y-1">{elements}</div>;
  };

  // Helper for inline markdown bold, links, code
  const formatInline = (text: string) => {
    // Links [title](url)
    const parts = text.split(/(\[.*?\]\(.*?\)|\*\*.*?\*\*|`.*?`)/g);
    return parts.map((part, i) => {
      if (part.startsWith("[") && part.includes("](")) {
        const m = part.match(/\[(.*?)\]\((.*?)\)/);
        if (m) {
          return (
            <a key={i} href={m[2]} target="_blank" rel="noreferrer" className="text-indigo-400 hover:text-indigo-300 underline underline-offset-2">
              {m[1]}
            </a>
          );
        }
      }
      if (part.startsWith("**") && part.endsWith("**")) {
        return <strong key={i} className="font-semibold text-zinc-100">{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith("`") && part.endsWith("`")) {
        return <code key={i} className="bg-zinc-800 text-indigo-300 px-1.5 py-0.5 rounded text-xs font-mono">{part.slice(1, -1)}</code>;
      }
      return part;
    });
  };

  return (
    <div className="flex h-screen w-full bg-zinc-950 text-zinc-100 overflow-hidden font-sans">
      {/* SIDEBAR */}
      <aside className="w-80 border-r border-zinc-800/80 bg-zinc-900/60 backdrop-blur-md flex flex-col justify-between shrink-0">
        <div className="p-5 overflow-y-auto flex-1 space-y-5">
          {/* Brand header */}
          <div className="flex items-center gap-3 pb-3 border-b border-zinc-800">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center font-black text-white shadow-lg shadow-indigo-500/20">
              ✍️
            </div>
            <div>
              <h1 className="font-bold text-sm tracking-wide text-zinc-100">Blog Writing Agent</h1>
              <p className="text-[11px] text-zinc-400">LangGraph • FastAPI • Next.js</p>
            </div>
          </div>

          {/* Topic Form */}
          <div className="space-y-3">
            <label className="text-xs font-semibold text-zinc-300 uppercase tracking-wider block">
              Topic / Research Prompt
            </label>
            <textarea
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Architecting Modern Multi-Agent AI Systems with LangGraph..."
              rows={4}
              disabled={generating}
              className="w-full bg-zinc-950/80 border border-zinc-800 rounded-lg p-3 text-xs text-zinc-100 placeholder-zinc-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 transition-all resize-none"
            />

            {/* Quick chips */}
            <div className="flex flex-wrap gap-1.5">
              {[
                "Quantum Computing in 2026",
                "DeepSeek-V3 vs Llama 3",
                "LangGraph Multi-Agent Architecture",
              ].map((chip) => (
                <button
                  key={chip}
                  type="button"
                  onClick={() => setTopic(chip)}
                  disabled={generating}
                  className="text-[10px] bg-zinc-800/60 hover:bg-zinc-800 text-zinc-400 hover:text-zinc-200 px-2 py-1 rounded transition-colors"
                >
                  {chip}
                </button>
              ))}
            </div>

            <div className="pt-2">
              <label className="text-xs font-semibold text-zinc-300 uppercase tracking-wider block mb-1">
                As-Of Date
              </label>
              <input
                type="date"
                value={asOf}
                onChange={(e) => setAsOf(e.target.value)}
                disabled={generating}
                className="w-full bg-zinc-950/80 border border-zinc-800 rounded-lg p-2 text-xs text-zinc-200 focus:outline-none focus:ring-1 focus:ring-indigo-500"
              />
            </div>

            <button
              onClick={handleGenerate}
              disabled={generating || !topic.trim()}
              className="w-full py-2.5 px-4 rounded-lg bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:opacity-40 disabled:pointer-events-none text-white font-medium text-xs shadow-md shadow-indigo-600/20 transition-all flex items-center justify-center gap-2"
            >
              {generating ? (
                <>
                  <div className="h-3.5 w-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Generating Post...
                </>
              ) : (
                <>🚀 Generate Blog</>
              )}
            </button>
          </div>

          {/* Past blogs section */}
          <div className="pt-4 border-t border-zinc-800/80">
            <div className="flex items-center justify-between mb-2">
              <h2 className="text-xs font-semibold text-zinc-400 uppercase tracking-wider">Past Blogs</h2>
              <button onClick={fetchPastBlogs} className="text-[10px] text-zinc-500 hover:text-zinc-300">
                Refresh
              </button>
            </div>
            {pastBlogs.length === 0 ? (
              <p className="text-[11px] text-zinc-500 italic">No saved blogs found.</p>
            ) : (
              <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1">
                {pastBlogs.map((b) => (
                  <div
                    key={b.filename}
                    onClick={() => loadPastBlog(b.filename)}
                    className="group p-2 rounded-lg bg-zinc-950/40 hover:bg-zinc-800/60 border border-zinc-800/60 cursor-pointer transition-all"
                  >
                    <div className="text-xs font-medium text-zinc-200 truncate group-hover:text-indigo-400">
                      {b.title}
                    </div>
                    <div className="flex items-center justify-between text-[10px] text-zinc-500 mt-1">
                      <span>{b.filename}</span>
                      <span>{(b.size_bytes / 1024).toFixed(1)} KB</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Footer info */}
        <div className="p-3 border-t border-zinc-800 text-[10px] text-zinc-500 text-center">
          OpenAI / OpenRouter • Tavily / DDG • LangGraph
        </div>
      </aside>

      {/* MAIN CONTENT AREA */}
      <main className="flex-1 flex flex-col min-w-0 bg-zinc-950 overflow-hidden">
        {/* TOP STATUS / STEPPER BAR */}
        <header className="px-6 py-3.5 border-b border-zinc-800/80 bg-zinc-900/30 flex items-center justify-between gap-4">
          {/* Stepper nodes */}
          <div className="flex items-center gap-1 sm:gap-2">
            {NODES.map((n, i) => {
              const isCurrent = currentNode === n;
              const isDone = currentNode === "done" || (currentNode && NODES.indexOf(currentNode) > i);
              return (
                <div key={n} className="flex items-center">
                  <div
                    className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-medium transition-all ${
                      isCurrent
                        ? "bg-indigo-600/30 text-indigo-300 border border-indigo-500/50 shadow-sm"
                        : isDone
                        ? "bg-emerald-950/40 text-emerald-400 border border-emerald-800/50"
                        : "bg-zinc-900 text-zinc-500 border border-zinc-800"
                    }`}
                  >
                    {isCurrent ? (
                      <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 animate-ping" />
                    ) : isDone ? (
                      <span>✓</span>
                    ) : (
                      <span className="opacity-50">{i + 1}</span>
                    )}
                    <span className="capitalize">{n}</span>
                  </div>
                  {i < NODES.length - 1 && <span className="text-zinc-600 mx-1">→</span>}
                </div>
              );
            })}
          </div>

          {/* Quick Metrics */}
          {summary && (
            <div className="hidden lg:flex items-center gap-3 text-xs text-zinc-400">
              <span className="bg-zinc-900 px-2 py-0.5 rounded border border-zinc-800">
                Mode: <strong className="text-zinc-200">{summary.mode || "standard"}</strong>
              </span>
              <span className="bg-zinc-900 px-2 py-0.5 rounded border border-zinc-800">
                Evidence: <strong className="text-zinc-200">{summary.evidence_count ?? 0}</strong>
              </span>
              <span className="bg-zinc-900 px-2 py-0.5 rounded border border-zinc-800">
                Sections: <strong className="text-zinc-200">{summary.sections_done ?? 0}</strong>
              </span>
            </div>
          )}
        </header>

        {/* ERROR BANNER */}
        {errorMsg && (
          <div className="bg-rose-950/60 border-b border-rose-900 px-6 py-2.5 text-xs text-rose-300 flex items-center justify-between">
            <span>⚠️ {errorMsg}</span>
            <button onClick={() => setErrorMsg(null)} className="hover:text-white">✕</button>
          </div>
        )}

        {/* NAVIGATION TABS */}
        <div className="px-6 border-b border-zinc-800 flex items-center justify-between bg-zinc-900/20">
          <div className="flex gap-2">
            {[
              { id: "preview", label: "📝 Markdown Preview" },
              { id: "plan", label: `🧩 Plan ${plan ? `(${plan.tasks.length})` : ""}` },
              { id: "evidence", label: `🔎 Evidence ${evidence.length ? `(${evidence.length})` : ""}` },
              { id: "images", label: `🖼️ Images ${imageSpecs.length ? `(${imageSpecs.length})` : ""}` },
              { id: "logs", label: `🧾 Logs ${logs.length ? `(${logs.length})` : ""}` },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`py-3 px-3.5 text-xs font-medium border-b-2 transition-all ${
                  activeTab === tab.id
                    ? "border-indigo-500 text-indigo-400 bg-zinc-900/40"
                    : "border-transparent text-zinc-400 hover:text-zinc-200 hover:bg-zinc-900/20"
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Action buttons on tab right */}
          {finalMd && (
            <div className="flex items-center gap-2 py-2">
              <button
                onClick={() => setRawPreview(!rawPreview)}
                className="text-xs px-2.5 py-1 rounded bg-zinc-800/80 hover:bg-zinc-800 text-zinc-300 transition-colors"
              >
                {rawPreview ? "Show Rendered" : "Show Raw"}
              </button>
              <a
                href={`/api/download/md/${filename}`}
                className="text-xs px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-200 flex items-center gap-1 transition-colors"
              >
                ⬇️ Markdown
              </a>
              <a
                href={`/api/download/bundle/${filename}`}
                className="text-xs px-2.5 py-1 rounded bg-indigo-600/80 hover:bg-indigo-600 text-white flex items-center gap-1 transition-colors"
              >
                📦 Bundle (ZIP)
              </a>
            </div>
          )}
        </div>

        {/* TAB CONTENTS */}
        <div className="flex-1 overflow-y-auto p-8 max-w-5xl mx-auto w-full">
          {/* TAB 1: MARKDOWN PREVIEW */}
          {activeTab === "preview" && (
            <div>
              {finalMd ? (
                rawPreview ? (
                  <pre className="p-4 rounded-xl bg-zinc-900 border border-zinc-800 text-zinc-200 font-mono text-xs whitespace-pre-wrap leading-relaxed">
                    {finalMd}
                  </pre>
                ) : (
                  <article className="prose prose-invert max-w-none">{renderMarkdown(finalMd)}</article>
                )
              ) : (
                <div className="h-96 flex flex-col items-center justify-center text-center p-6 border border-dashed border-zinc-800 rounded-2xl bg-zinc-900/20">
                  <div className="text-4xl mb-3">📄</div>
                  <h3 className="text-base font-semibold text-zinc-200">No blog generated yet</h3>
                  <p className="text-xs text-zinc-500 max-w-md mt-1">
                    Enter a topic in the sidebar and click <strong>Generate Blog</strong> to begin the autonomous multi-agent workflow.
                  </p>
                </div>
              )}
            </div>
          )}

          {/* TAB 2: PLAN */}
          {activeTab === "plan" && (
            <div className="space-y-6">
              {plan ? (
                <>
                  <div className="p-5 rounded-xl bg-zinc-900 border border-zinc-800 space-y-3">
                    <h2 className="text-lg font-bold text-white">{plan.blog_title}</h2>
                    <div className="grid grid-cols-3 gap-4 pt-2 text-xs">
                      <div>
                        <span className="text-zinc-500 block">Audience</span>
                        <span className="text-zinc-200 font-medium">{plan.audience}</span>
                      </div>
                      <div>
                        <span className="text-zinc-500 block">Tone</span>
                        <span className="text-zinc-200 font-medium">{plan.tone}</span>
                      </div>
                      <div>
                        <span className="text-zinc-500 block">Blog Kind</span>
                        <span className="inline-block px-2 py-0.5 rounded bg-indigo-950 text-indigo-300 font-medium border border-indigo-800">
                          {plan.blog_kind}
                        </span>
                      </div>
                    </div>
                    {plan.constraints && plan.constraints.length > 0 && (
                      <div className="pt-2 text-xs text-zinc-400">
                        <span className="text-zinc-500 block mb-1">Constraints:</span>
                        <ul className="list-disc list-inside space-y-0.5">
                          {plan.constraints.map((c, i) => (
                            <li key={i}>{c}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  {/* Task outline table */}
                  <div className="rounded-xl border border-zinc-800 overflow-hidden bg-zinc-900/40">
                    <div className="px-4 py-3 bg-zinc-900/80 border-b border-zinc-800 text-xs font-semibold text-zinc-300">
                      Post Structure & Tasks ({plan.tasks.length} sections)
                    </div>
                    <div className="divide-y divide-zinc-800">
                      {plan.tasks.map((t) => (
                        <div key={t.id} className="p-4 hover:bg-zinc-900/50 transition-colors space-y-2">
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-2">
                              <span className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-300 text-xs font-mono font-bold">
                                #{t.id}
                              </span>
                              <h4 className="text-sm font-semibold text-zinc-100">{t.title}</h4>
                            </div>
                            <span className="text-xs text-zinc-400 font-mono">~{t.target_words} words</span>
                          </div>
                          <p className="text-xs text-zinc-400">{t.goal}</p>
                          <div className="flex flex-wrap gap-1.5 pt-1">
                            {t.requires_research && (
                              <span className="text-[10px] px-2 py-0.5 rounded bg-sky-950 text-sky-300 border border-sky-800">
                                🔎 Needs Research
                              </span>
                            )}
                            {t.requires_citations && (
                              <span className="text-[10px] px-2 py-0.5 rounded bg-amber-950 text-amber-300 border border-amber-800">
                                🔗 Citations
                              </span>
                            )}
                            {t.requires_code && (
                              <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-950 text-emerald-300 border border-emerald-800">
                                💻 Code Snippet
                              </span>
                            )}
                            {t.tags?.map((tag) => (
                              <span key={tag} className="text-[10px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-400">
                                #{tag}
                              </span>
                            ))}
                          </div>
                          {t.bullets && (
                            <ul className="text-xs text-zinc-400 list-disc list-inside space-y-0.5 pt-1">
                              {t.bullets.map((b, bi) => (
                                <li key={bi}>{b}</li>
                              ))}
                            </ul>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </>
              ) : (
                <p className="text-xs text-zinc-500 text-center py-12">No plan generated yet.</p>
              )}
            </div>
          )}

          {/* TAB 3: EVIDENCE */}
          {activeTab === "evidence" && (
            <div className="space-y-4">
              {evidence.length > 0 ? (
                <div className="grid gap-3">
                  {evidence.map((item, i) => (
                    <div key={i} className="p-4 rounded-xl bg-zinc-900 border border-zinc-800 space-y-2 hover:border-zinc-700 transition-colors">
                      <div className="flex items-start justify-between gap-4">
                        <a
                          href={item.url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-sm font-semibold text-indigo-400 hover:text-indigo-300 hover:underline flex items-center gap-1"
                        >
                          {item.title || item.url} <span className="text-xs">↗</span>
                        </a>
                        <span className="text-[11px] px-2 py-0.5 rounded bg-zinc-800 text-zinc-400 shrink-0 font-mono">
                          {item.published_at || item.source || "web"}
                        </span>
                      </div>
                      {item.snippet && <p className="text-xs text-zinc-300 leading-relaxed">{item.snippet}</p>}
                      <div className="text-[11px] text-zinc-500 font-mono truncate">{item.url}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-zinc-500 text-center py-12">
                  No evidence returned (closed_book mode or no search queries ran).
                </p>
              )}
            </div>
          )}

          {/* TAB 4: IMAGES */}
          {activeTab === "images" && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-zinc-200">
                  Synthesized Diagrams & Images ({imageSpecs.length})
                </h3>
                {imageSpecs.length > 0 && (
                  <a
                    href="/api/download/images"
                    className="text-xs px-3 py-1.5 rounded-lg bg-zinc-800 hover:bg-zinc-700 text-zinc-200 transition-colors"
                  >
                    ⬇️ Download All Images (.zip)
                  </a>
                )}
              </div>

              {imageSpecs.length > 0 ? (
                <div className="grid md:grid-cols-2 gap-4">
                  {imageSpecs.map((spec, i) => (
                    <div key={i} className="rounded-xl border border-zinc-800 bg-zinc-900/60 overflow-hidden space-y-3 p-3">
                      <div className="aspect-video w-full rounded-lg bg-zinc-950 overflow-hidden flex items-center justify-center border border-zinc-800">
                        <img
                          src={`/api/images/${spec.filename}`}
                          alt={spec.alt}
                          className="w-full h-full object-cover"
                          onError={(e) => {
                            (e.target as any).style.display = "none";
                          }}
                        />
                      </div>
                      <div>
                        <div className="text-xs font-semibold text-zinc-200">{spec.caption}</div>
                        <div className="text-[11px] text-zinc-400 mt-1">{spec.alt}</div>
                        <div className="text-[10px] text-zinc-500 font-mono mt-2 bg-zinc-950 p-2 rounded border border-zinc-800/80">
                          <strong>Prompt:</strong> {spec.prompt}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-zinc-500 text-center py-12">No images generated for this blog.</p>
              )}
            </div>
          )}

          {/* TAB 5: LOGS */}
          {activeTab === "logs" && (
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-xs text-zinc-400">Live Agent Event Stream</span>
                <button
                  onClick={() => setLogs([])}
                  className="text-xs px-2.5 py-1 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-400 hover:text-zinc-200"
                >
                  Clear Logs
                </button>
              </div>
              <div className="h-[520px] rounded-xl bg-zinc-950 border border-zinc-800 p-4 font-mono text-xs text-emerald-400 overflow-y-auto space-y-1">
                {logs.map((log, i) => (
                  <div key={i} className="leading-relaxed whitespace-pre-wrap">{log}</div>
                ))}
                <div ref={logsEndRef} />
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}