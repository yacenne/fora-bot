// Step 1 of 3 (Time estimate: 3 minutes)
// Path: app/page.jsx
"use client";

import { useState } from "react";

export default function MyApp() {
  const [input, setInput] = useState("");
  const [reply, setReply] = useState("");
  const [loading, setLoading] = useState(false);

  async function sendMesseges() {
    setLoading(true);
    setReply("");

    const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt: input }),
    });

    if (!res.body) {
      console.error("No response body received");
      setLoading(false);
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let done = false;

    while (!done) {
      const { value, done: doneReading } = await reader.read();
      done = doneReading;
      if (value) {
        const chunk = decoder.decode(value, { stream: true });
        setReply((prev) => prev + chunk);
      }
    }

    setLoading(false);
  }

  return (
    <main style={{ padding: "2rem" }}>
      <h1>Fora AI</h1>

      <input
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder="ask anything"
      />

      <button onClick={sendMesseges} disabled={loading}>
        {loading ? "Thinking..." : "Send"}
      </button>
      <p>{reply}</p>
    </main>
  );
}