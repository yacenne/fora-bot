"use client";

import { useState } from "react";


export default function Home() {
  const [prompt, setPrompt] = useState("");
  const [messages, setMessages] = useState<{ role: string; text: string }[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const sendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim() || isLoading) return;

    const newMessages = [...messages, { role: "user", text: prompt }];
    setMessages(newMessages);
    setPrompt("");
    setIsLoading(true);

    try {
      // Send message to FastAPI server
      const response = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ prompt }),
      });

      if (!response.ok) {
        throw new Error("Failed to get response from server");
      }

      const data = await response.json();

      // Add AI response to UI
      setMessages([...newMessages, { role: "ai", text: data.response }]);
    } catch (error) {
      console.error(error);
      setMessages([...newMessages, { role: "system", text: "Error: Could not reach the chatbot server." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <main className="flex-1 flex flex-col max-w-2xl mx-auto w-full p-4 justify-between h-[90vh]">
      <h1 className="text-3xl font-bold text-center mb-6">Fora AI Chatbot</h1>

      {/* Messages Feed */}
      <div className="flex-1 overflow-y-auto border rounded p-4 mb-4 bg-gray-50 flex flex-col gap-2">
        {messages.length === 0 && (
          <p className="text-gray-400 text-center my-auto">Start a conversation!</p>
        )}
        {messages.map((msg, index) => (
          <div
            key={index}
            className={`p-3 rounded-lg max-w-[80%] ${
              msg.role === "user"
                ? "bg-blue-500 text-white self-end"
                : msg.role === "system"
                ? "bg-red-100 text-red-700 self-center"
                : "bg-gray-200 text-black self-start"
            }`}
          >
            {msg.text}
          </div>
        ))}
        {isLoading && (
          <div className="bg-gray-200 text-gray-500 self-start p-3 rounded-lg animate-pulse">
            AI is thinking...
          </div>
        )}
      </div>

      {/* Input Form */}
      <form onSubmit={sendMessage} className="flex gap-2">
        <input
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Ask a question..."
          className="flex-1 border p-3 rounded text-black outline-none focus:border-blue-500"
          disabled={isLoading}
        />
        <button
          type="submit"
          disabled={isLoading}
          className="bg-blue-600 hover:bg-blue-700 text-white px-6 rounded font-semibold disabled:bg-blue-300"
        >
          Send
        </button>
      </form>
    </main>
  );
}