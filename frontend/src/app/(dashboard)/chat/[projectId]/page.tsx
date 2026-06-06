"use client";

import { useState, useRef, useEffect } from "react";
import { useParams } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { chatApi } from "@/lib/api";
import { Send, Bot, User, Loader2, MessageSquare, BrainCircuit } from "lucide-react";
import { clsx } from "clsx";
import ReactMarkdown from "react-markdown";
import type { ChatMessage, ChatSession } from "@/types";

const SUGGESTIONS = [
  "Why did you choose XGBoost as the best model?",
  "What are the most important features?",
  "Show me the model comparison results.",
  "What data quality issues were found?",
  "Explain the model's predictions.",
  "What are the key recommendations?",
];

export default function ChatPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const qc = useQueryClient();
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const endRef = useRef<HTMLDivElement>(null);

  const { data: sessions } = useQuery({
    queryKey: ["chat-sessions", projectId],
    queryFn: () => chatApi.listSessions(projectId),
  });

  useEffect(() => {
    if (sessions?.[0] && !sessionId) {
      setSessionId(sessions[0].id);
      setMessages(sessions[0].messages);
    }
  }, [sessions]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const createSession = useMutation({
    mutationFn: () => chatApi.createSession(projectId),
    onSuccess: (session) => {
      setSessionId(session.id);
      setMessages([]);
      qc.invalidateQueries({ queryKey: ["chat-sessions", projectId] });
    },
  });

  const sendMessage = useMutation({
    mutationFn: async (content: string) => {
      let sid = sessionId;
      if (!sid) {
        const session = await chatApi.createSession(projectId);
        sid = session.id;
        setSessionId(sid);
      }
      return chatApi.sendMessage(projectId, sid!, content);
    },
    onMutate: (content) => {
      const userMsg: ChatMessage = {
        id: crypto.randomUUID(),
        session_id: sessionId ?? "",
        role: "user",
        content,
        context_used: null,
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);
    },
    onSuccess: (data) => {
      setMessages((prev) => [...prev, data.message]);
    },
  });

  const handleSend = () => {
    const text = input.trim();
    if (!text || sendMessage.isPending) return;
    setInput("");
    sendMessage.mutate(text);
  };

  return (
    <div className="flex flex-col h-full p-6 max-w-4xl mx-auto w-full">
      <div className="mb-6">
        <h1 className="text-3xl font-bold text-white">AI Assistant</h1>
        <p className="text-slate-400 mt-1">Ask questions about your dataset, models, and results</p>
      </div>

      {/* Chat container */}
      <div className="flex-1 card flex flex-col min-h-0 overflow-hidden">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full gap-6 py-8">
              <div className="p-4 rounded-2xl bg-gradient-to-br from-brand-500/20 to-cyan-500/20 border border-brand-500/30">
                <BrainCircuit className="w-10 h-10 text-brand-400" />
              </div>
              <div className="text-center">
                <h3 className="text-lg font-semibold text-white mb-1">How can I help you?</h3>
                <p className="text-slate-400 text-sm">Ask me anything about your data science pipeline</p>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-lg">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => { setInput(s); }}
                    className="text-left text-sm text-slate-300 bg-slate-800/60 hover:bg-slate-700 border border-slate-700 rounded-lg px-3 py-2 transition-colors"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div key={msg.id} className={clsx("flex gap-3", msg.role === "user" ? "flex-row-reverse" : "flex-row")}>
                <div className={clsx("w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0",
                  msg.role === "user" ? "bg-brand-500" : "bg-slate-700"
                )}>
                  {msg.role === "user" ? <User className="w-4 h-4 text-white" /> : <Bot className="w-4 h-4 text-slate-300" />}
                </div>
                <div className={clsx(
                  "max-w-[80%] rounded-xl px-4 py-3 text-sm",
                  msg.role === "user" ? "bg-brand-600 text-white" : "bg-slate-800 text-slate-200"
                )}>
                  <ReactMarkdown className="prose prose-invert prose-sm max-w-none">{msg.content}</ReactMarkdown>
                  {msg.context_used && msg.context_used.length > 0 && (
                    <div className="mt-2 pt-2 border-t border-slate-700 flex flex-wrap gap-1">
                      {msg.context_used.map((src, i) => (
                        <span key={i} className="text-xs bg-slate-700 text-slate-400 rounded px-1.5 py-0.5">
                          {src.source} ({src.score?.toFixed(2)})
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))
          )}
          {sendMessage.isPending && (
            <div className="flex gap-3">
              <div className="w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center">
                <Bot className="w-4 h-4 text-slate-300" />
              </div>
              <div className="bg-slate-800 rounded-xl px-4 py-3">
                <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
              </div>
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Input */}
        <div className="border-t border-slate-700 p-4">
          <div className="flex gap-3">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && handleSend()}
              placeholder="Ask about your dataset, models, or results…"
              className="input flex-1"
            />
            <button onClick={handleSend} disabled={!input.trim() || sendMessage.isPending} className="btn-primary px-4 py-2">
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
