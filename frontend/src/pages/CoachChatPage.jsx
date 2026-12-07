import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  BookOpen,
  ChevronDown,
  ChevronUp,
  Plus,
  RefreshCw,
  Send,
  Sparkles,
  Trash2,
} from "lucide-react";
import { extractErrorMessage } from "../api/client";
import { chatApi } from "../api/endpoints";
import { streamCoachingPrompt } from "../api/sseClient";
import { Badge, Button, Card } from "../components/ui/UI";
import { QUICK_COACHING_PROMPTS, TOPIC_CATEGORIES } from "../utils/constants";

function CitationList({ sources }) {
  const [open, setOpen] = useState(false);
  if (!sources || sources.length === 0) return null;

  return (
    <div className="mt-3 border-t border-slate-700/70 pt-2">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        className="flex items-center gap-1.5 text-xs font-medium text-emerald-400 hover:text-emerald-300"
      >
        <BookOpen className="h-3.5 w-3.5" />
        {sources.length} Coaching Knowledge Source{sources.length > 1 ? "s" : ""}
        {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
      </button>
      {open && (
        <div className="mt-2 space-y-2">
          {sources.map((src, idx) => (
            <div
              key={`${src.title}-${idx}`}
              className="rounded-xl border border-slate-800 bg-slate-950/90 p-2.5 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-200">{src.title}</span>
                <div className="flex items-center gap-1.5">
                  <Badge tone="slate">{src.category}</Badge>
                  {typeof src.score === "number" && (
                    <span className="text-[11px] text-emerald-400">
                      {Math.round(src.score * 100)}% match
                    </span>
                  )}
                </div>
              </div>
              <p className="mt-1 text-slate-400 leading-relaxed">{src.excerpt}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function CoachChatPage() {
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const [activeSessionId, setActiveSessionId] = useState(null);
  const [selectedTopic, setSelectedTopic] = useState(searchParams.get("topic") || "general");
  const [input, setInput] = useState("");
  const [localMessages, setLocalMessages] = useState([]);
  const [streaming, setStreaming] = useState(false);
  const [streamError, setStreamError] = useState("");
  const [lastFailedPrompt, setLastFailedPrompt] = useState(null);
  const bottomRef = useRef(null);

  const { data: sessions = [] } = useQuery({
    queryKey: ["chat-sessions"],
    queryFn: chatApi.listSessions,
  });

  const { data: sessionDetail } = useQuery({
    queryKey: ["chat-session", activeSessionId],
    queryFn: () => chatApi.getSession(activeSessionId),
    enabled: Boolean(activeSessionId),
  });

  useEffect(() => {
    if (!activeSessionId && sessions.length > 0) {
      setActiveSessionId(sessions[0].id);
    }
  }, [sessions, activeSessionId]);

  useEffect(() => {
    if (sessionDetail?.messages) {
      setLocalMessages(sessionDetail.messages);
    }
  }, [sessionDetail]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [localMessages, streaming]);

  const createSessionMutation = useMutation({
    mutationFn: (topic) =>
      chatApi.createSession({ title: "Coaching Session", topic_category: topic }),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ["chat-sessions"] });
      setActiveSessionId(created.id);
      setLocalMessages([]);
    },
  });

  const deleteSessionMutation = useMutation({
    mutationFn: chatApi.deleteSession,
    onSuccess: (_, deletedId) => {
      queryClient.invalidateQueries({ queryKey: ["chat-sessions"] });
      if (activeSessionId === deletedId) {
        setActiveSessionId(null);
        setLocalMessages([]);
      }
    },
  });

  const sendMessage = async (promptText, overrideTopic) => {
    const trimmed = promptText.trim();
    if (!trimmed || streaming) return;

    setStreamError("");
    setLastFailedPrompt(null);
    const topicToUse = overrideTopic || selectedTopic;
    let targetSessionId = activeSessionId;

    if (!targetSessionId) {
      try {
        const created = await chatApi.createSession({
          title: trimmed.slice(0, 60),
          topic_category: topicToUse,
        });
        targetSessionId = created.id;
        setActiveSessionId(created.id);
        queryClient.invalidateQueries({ queryKey: ["chat-sessions"] });
      } catch (err) {
        setStreamError(extractErrorMessage(err));
        return;
      }
    }

    const tempUserId = `user-${Date.now()}`;
    const tempAssistantId = `assistant-${Date.now()}`;

    setLocalMessages((prev) => [
      ...prev,
      { id: tempUserId, sender: "user", content: trimmed },
      { id: tempAssistantId, sender: "assistant", content: "", retrieved_sources: [] },
    ]);
    setInput("");
    setStreaming(true);

    try {
      await streamCoachingPrompt({
        sessionId: targetSessionId,
        message: trimmed,
        topicCategory: topicToUse,
        onSources: (sources) => {
          setLocalMessages((prev) =>
            prev.map((m) =>
              m.id === tempAssistantId ? { ...m, retrieved_sources: sources } : m
            )
          );
        },
        onReset: () => {
          setLocalMessages((prev) =>
            prev.map((m) => (m.id === tempAssistantId ? { ...m, content: "" } : m))
          );
        },
        onToken: (token) => {
          setLocalMessages((prev) =>
            prev.map((m) =>
              m.id === tempAssistantId ? { ...m, content: (m.content || "") + token } : m
            )
          );
        },
        onDone: () => {
          setLastFailedPrompt(null);
          queryClient.invalidateQueries({ queryKey: ["chat-session", targetSessionId] });
          queryClient.invalidateQueries({ queryKey: ["chat-sessions"] });
        },
        onError: (errPayload) => {
          setLocalMessages((prev) =>
            prev.filter((m) => !(m.id === tempAssistantId && !m.content))
          );
          setLastFailedPrompt({ text: trimmed, topic: topicToUse });
          setStreamError(
            errPayload.message ||
              "The AI Coach is temporarily busy. Please wait a moment and try again."
          );
        },
      });
    } catch (err) {
      setLocalMessages((prev) =>
        prev.filter((m) => !(m.id === tempAssistantId && !m.content))
      );
      setLastFailedPrompt({ text: trimmed, topic: topicToUse });
      setStreamError(
        err.message || "Unable to reach the AI Coach right now. Please try again."
      );
    } finally {
      setStreaming(false);
    }
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 h-[calc(100vh-8rem)] min-h-[540px]">
      {/* Sessions Sidebar */}
      <Card className="lg:col-span-3 flex flex-col gap-3 overflow-hidden">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Coaching Sessions</h2>
          <Button
            size="sm"
            onClick={() => createSessionMutation.mutate(selectedTopic)}
            loading={createSessionMutation.isPending}
          >
            <Plus className="h-3.5 w-3.5" />
            New
          </Button>
        </div>

        <div className="flex-1 overflow-y-auto space-y-1.5 pr-1">
          {sessions.map((s) => (
            <div
              key={s.id}
              onClick={() => setActiveSessionId(s.id)}
              className={`group flex items-center justify-between rounded-xl px-3 py-2 text-xs cursor-pointer transition ${
                s.id === activeSessionId
                  ? "bg-emerald-500/15 border border-emerald-500/30 text-emerald-200"
                  : "text-slate-300 hover:bg-slate-800/80"
              }`}
            >
              <div className="min-w-0">
                <p className="truncate font-medium">{s.title}</p>
                <p className="text-[11px] text-slate-500">{s.topic_category.replace("_", " ")}</p>
              </div>
              <button
                type="button"
                onClick={(e) => {
                  e.stopPropagation();
                  deleteSessionMutation.mutate(s.id);
                }}
                className="opacity-0 group-hover:opacity-100 p-1 text-slate-400 hover:text-rose-400"
                title="Delete session"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
          {sessions.length === 0 && (
            <p className="text-xs text-slate-500 py-4 text-center">
              Ask a question below to start your first coaching session.
            </p>
          )}
        </div>
      </Card>

      {/* Main Chat Panel */}
      <Card className="lg:col-span-9 flex flex-col overflow-hidden p-0">
        {/* Topic Filter Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-4 py-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-emerald-400" />
            <span className="text-sm font-semibold text-white">AI Cricket Coach</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {TOPIC_CATEGORIES.map((topic) => (
              <button
                key={topic.value}
                type="button"
                onClick={() => setSelectedTopic(topic.value)}
                className={`rounded-full px-2.5 py-1 text-xs font-medium transition ${
                  selectedTopic === topic.value
                    ? "bg-emerald-500 text-slate-950"
                    : "bg-slate-800 text-slate-300 hover:bg-slate-700"
                }`}
              >
                {topic.label}
              </button>
            ))}
          </div>
        </div>

        {/* Messages Feed */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {localMessages.length === 0 && (
            <div className="mx-auto max-w-2xl py-8 text-center space-y-5">
              <h3 className="text-lg font-semibold text-white">
                Ask about batting, pace/spin bowling, tactics, or fitness
              </h3>
              <p className="text-sm text-slate-400">
                Responses combine your Player Profile & recent Performance Logs with curated cricket
                coaching manuals retrieved via pgvector RAG.
              </p>
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 text-left">
                {QUICK_COACHING_PROMPTS.map((item) => (
                  <button
                    key={item.label}
                    type="button"
                    onClick={() => {
                      setSelectedTopic(item.topic);
                      sendMessage(item.prompt, item.topic);
                    }}
                    className="rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs text-slate-300 hover:border-emerald-500/40 hover:text-white transition"
                  >
                    <span className="block font-semibold text-emerald-400 mb-1">
                      {item.label}
                    </span>
                    <span className="line-clamp-2 text-slate-400">{item.prompt}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {localMessages.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.sender === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                  msg.sender === "user"
                    ? "bg-emerald-500/20 border border-emerald-500/30 text-slate-100"
                    : "bg-slate-950/90 border border-slate-800 text-slate-200"
                }`}
              >
                {msg.sender === "user" ? (
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                ) : (
                  <div className="prose-coach">
                    {msg.content ? (
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>{msg.content}</ReactMarkdown>
                    ) : (
                      <span className="text-xs text-slate-400 animate-pulse">
                        Analyzing technique & retrieving drills...
                      </span>
                    )}
                    <CitationList sources={msg.retrieved_sources} />
                  </div>
                )}
              </div>
            </div>
          ))}
          <div ref={bottomRef} />
        </div>

        {/* Input Form */}
        <div className="border-t border-slate-800 p-3 space-y-2">
          {streamError && (
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-300">
              <span>{streamError}</span>
              {lastFailedPrompt && (
                <Button
                  type="button"
                  size="sm"
                  variant="secondary"
                  disabled={streaming}
                  onClick={() => sendMessage(lastFailedPrompt.text, lastFailedPrompt.topic)}
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Retry
                </Button>
              )}
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage(input);
            }}
            className="flex gap-2"
          >
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={streaming}
              placeholder="Describe a technical issue, match scenario, or drill request..."
              className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:border-emerald-500 focus:outline-none"
            />
            <Button type="submit" loading={streaming} disabled={!input.trim()}>
              <Send className="h-4 w-4" />
              Send
            </Button>
          </form>
        </div>
      </Card>
    </div>
  );
}
