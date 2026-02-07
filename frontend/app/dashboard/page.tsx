"use client";

import type { ExtractResponse, RagResponse } from "@/lib/types";
import { clsx, type ClassValue } from "clsx";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertCircle,
  Bot,
  CheckCircle2,
  ChevronRight,
  FileJson,
  FileText,
  History,
  Layers,
  Loader2,
  MessageSquare,
  Plus,
  Search,
  Send,
  Sparkles,
  User,
  X,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { twMerge } from "tailwind-merge";

interface DocumentRecord {
  document_id: string;
  source_uri: string;
  doc_type: string;
  created_at: string;
  metadata: Record<string, any>;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  citations?: RagResponse["citations"];
  metrics?: {
    confidence: number;
    groundedness: number;
    latency: number;
  };
}

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8080";
const quickPrompts = [
  "Summarize key findings",
  "Extract critical risks",
  "List action items",
];

function toDocName(doc: DocumentRecord) {
  return (
    doc.metadata?.original_filename ||
    doc.source_uri.split(/[/\\]/).pop() ||
    "Untitled document"
  );
}

export default function DashboardPage() {
  const [activeTab, setActiveTab] = useState<"chat" | "extract">("chat");
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
  const [isLoadingDocs, setIsLoadingDocs] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [docSearch, setDocSearch] = useState("");

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [isThinking, setIsThinking] = useState(false);
  const chatContainerRef = useRef<HTMLDivElement>(null);

  const [extractSchema, setExtractSchema] = useState("policy_fields_v1");
  const [extractResult, setExtractResult] = useState<ExtractResponse | null>(
    null,
  );
  const [isExtracting, setIsExtracting] = useState(false);

  const [userId] = useState("demo-user");
  const [userRole] = useState("admin");

  const filteredDocuments = useMemo(() => {
    if (!docSearch.trim()) return documents;
    const search = docSearch.toLowerCase();
    return documents.filter((doc) => {
      const name = toDocName(doc).toLowerCase();
      return (
        name.includes(search) || doc.doc_type.toLowerCase().includes(search)
      );
    });
  }, [documents, docSearch]);

  const selectedDoc = documents.find((d) => d.document_id === selectedDocId);

  useEffect(() => {
    fetchDocuments();
  }, []);

  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop =
        chatContainerRef.current.scrollHeight;
    }
  }, [messages, isThinking]);

  async function fetchDocuments() {
    setIsLoadingDocs(true);
    try {
      const res = await fetch(`${API_BASE}/v1/documents?limit=50`);
      if (res.ok) {
        const data = await res.json();
        setDocuments(data);
      }
    } catch (e) {
      console.error("Failed to fetch documents", e);
    } finally {
      setIsLoadingDocs(false);
    }
  }

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_BASE}/v1/upload`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) throw new Error(await res.text());

      const data = await res.json();
      await fetchDocuments();
      setSelectedDocId(data.document_id);
    } catch (err) {
      alert(
        "Upload failed: " + (err instanceof Error ? err.message : String(err)),
      );
    } finally {
      setIsUploading(false);
      e.target.value = "";
    }
  }

  async function submitQuestion(question: string) {
    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: "user",
      text: question,
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setIsThinking(true);

    try {
      const res = await fetch(`${API_BASE}/v1/rag/query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          user_id: userId,
          role: userRole,
          filters: selectedDocId ? { document_id: selectedDocId } : {},
        }),
      });

      if (!res.ok) throw new Error(await res.text());
      const data: RagResponse = await res.json();

      setMessages((prev) => [
        ...prev,
        {
          id: (Date.now() + 1).toString(),
          role: "assistant",
          text: data.answer,
          citations: data.citations,
          metrics: {
            confidence: data.confidence,
            groundedness: data.groundedness,
            latency: data.latency_ms,
          },
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString(),
          role: "assistant",
          text:
            "Sorry, I encountered an error processing your request: " +
            (err instanceof Error ? err.message : String(err)),
        },
      ]);
    } finally {
      setIsThinking(false);
    }
  }

  async function handleSendMessage(e: FormEvent) {
    e.preventDefault();
    if (!input.trim() || isThinking) return;
    await submitQuestion(input.trim());
  }

  async function handleExtract() {
    if (!selectedDocId) return;
    setIsExtracting(true);
    setExtractResult(null);

    try {
      const res = await fetch(`${API_BASE}/v1/extract`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          document_id: selectedDocId,
          schema_id: extractSchema,
          strict: true,
        }),
      });

      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setExtractResult(data);
    } catch (err) {
      alert(
        "Extraction failed: " +
          (err instanceof Error ? err.message : String(err)),
      );
    } finally {
      setIsExtracting(false);
    }
  }

  return (
    <div className="flex h-screen overflow-hidden bg-background">
      {/* Sidebar */}
      <aside className="relative flex w-80 shrink-0 flex-col border-r border-border/40 bg-card/30 backdrop-blur-xl">
        <div className="p-6">
          <div className="flex items-center gap-3 mb-8">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-lg shadow-primary/20">
              <Layers className="h-4 w-4" />
            </div>
            <span className="font-bold tracking-tight">Sources</span>
          </div>

          <div className="space-y-4">
            <label className="group relative flex cursor-pointer items-center justify-center gap-2 rounded-xl border border-dashed border-border/60 bg-muted/30 py-4 transition-all hover:bg-muted/50 hover:border-primary/40">
              <input
                type="file"
                className="hidden"
                onChange={handleFileUpload}
                disabled={isUploading}
              />
              {isUploading ? (
                <Loader2 className="h-4 w-4 animate-spin text-primary" />
              ) : (
                <Plus className="h-4 w-4 text-muted-foreground group-hover:text-primary" />
              )}
              <span className="text-xs font-semibold text-muted-foreground group-hover:text-foreground">
                {isUploading ? "Uploading..." : "Import Document"}
              </span>
            </label>

            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-muted-foreground" />
              <input
                value={docSearch}
                onChange={(e) => setDocSearch(e.target.value)}
                placeholder="Search collection..."
                className="w-full rounded-lg bg-muted/40 py-2 pl-9 pr-3 text-xs outline-none focus:ring-1 focus:ring-primary/30"
              />
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto px-4 pb-6 space-y-1">
          {isLoadingDocs ? (
            <div className="flex flex-col items-center justify-center py-20 gap-3 opacity-50">
              <Loader2 className="h-5 w-5 animate-spin" />
              <span className="text-[10px] uppercase tracking-widest font-bold">
                Synchronizing...
              </span>
            </div>
          ) : filteredDocuments.length === 0 ? (
            <div className="py-10 text-center opacity-40">
              <p className="text-xs font-medium">No sources available</p>
            </div>
          ) : (
            filteredDocuments.map((doc) => (
              <button
                key={doc.document_id}
                onClick={() => setSelectedDocId(doc.document_id)}
                className={cn(
                  "group w-full rounded-lg px-3 py-2.5 text-left transition-all",
                  selectedDocId === doc.document_id
                    ? "bg-primary/10 text-primary border border-primary/20"
                    : "hover:bg-muted/50 border border-transparent",
                )}
              >
                <div className="flex items-center gap-2 mb-1">
                  <FileText
                    className={cn(
                      "h-3.5 w-3.5",
                      selectedDocId === doc.document_id
                        ? "text-primary"
                        : "text-muted-foreground",
                    )}
                  />
                  <p
                    className="truncate text-xs font-bold leading-tight"
                    title={toDocName(doc)}
                  >
                    {toDocName(doc)}
                  </p>
                </div>
                <div className="flex items-center justify-between text-[10px] font-medium opacity-60 px-5">
                  <span>{doc.doc_type}</span>
                  <span>{new Date(doc.created_at).toLocaleDateString()}</span>
                </div>
              </button>
            ))
          )}
        </div>

        <div className="p-4 border-t border-border/40 bg-muted/20">
          <div className="flex items-center gap-3 px-2 py-1">
            <div className="h-8 w-8 rounded-full bg-gradient-to-tr from-primary/20 to-blue-500/20 border border-primary/20 flex items-center justify-center">
              <User className="h-4 w-4 text-primary" />
            </div>
            <div className="flex flex-col">
              <span className="text-[10px] font-bold uppercase tracking-tight text-muted-foreground leading-none">
                Console Operator
              </span>
              <span className="text-xs font-bold">{userId}</span>
            </div>
          </div>
        </div>
      </aside>

      {/* Main Area */}
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 items-center justify-between border-b border-border/40 px-6 glass">
          <div className="flex items-center gap-4">
            <nav className="flex items-center gap-1 rounded-full bg-muted/50 p-1 border border-border/50">
              <button
                onClick={() => setActiveTab("chat")}
                className={cn(
                  "flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-bold transition-all",
                  activeTab === "chat"
                    ? "bg-card text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                <MessageSquare className="h-3.5 w-3.5" /> Chat
              </button>
              <button
                onClick={() => setActiveTab("extract")}
                className={cn(
                  "flex items-center gap-2 rounded-full px-4 py-1.5 text-xs font-bold transition-all",
                  activeTab === "extract"
                    ? "bg-card text-foreground shadow-sm"
                    : "text-muted-foreground hover:text-foreground",
                )}
              >
                <FileJson className="h-3.5 w-3.5" /> Extract
              </button>
            </nav>

            <AnimatePresence mode="wait">
              {selectedDoc && (
                <motion.div
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  exit={{ opacity: 0, x: -10 }}
                  className="flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 pl-3 pr-2 py-1"
                >
                  <span className="text-[10px] font-bold text-primary">
                    SCOPED:
                  </span>
                  <span className="max-w-[180px] truncate text-[11px] font-bold text-foreground/80">
                    {toDocName(selectedDoc)}
                  </span>
                  <button
                    onClick={() => setSelectedDocId(null)}
                    className="rounded-full p-0.5 hover:bg-primary/10 hover:text-primary"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          <div className="flex items-center gap-3">
            <button className="flex h-8 w-8 items-center justify-center rounded-full bg-muted/50 hover:bg-muted transition-colors">
              <History className="h-4 w-4 text-muted-foreground" />
            </button>
            <div className="h-4 w-[1px] bg-border/50 mx-1" />
            <div className="flex items-center gap-2 text-[10px] font-black uppercase tracking-widest text-emerald-500 bg-emerald-500/5 px-3 py-1.5 rounded-full border border-emerald-500/20">
              <div className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
              Live System State
            </div>
          </div>
        </header>

        <div className="relative flex-1 overflow-hidden">
          <AnimatePresence mode="wait">
            {activeTab === "chat" ? (
              <motion.div
                key="chat"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="flex h-full flex-col items-center"
              >
                <div
                  ref={chatContainerRef}
                  className="w-full flex-1 overflow-y-auto px-6 py-8 space-y-8 scroll-smooth"
                >
                  {messages.length === 0 ? (
                    <div className="mx-auto flex max-w-2xl flex-col items-center pt-20 text-center space-y-6">
                      <div className="relative">
                        <div className="absolute -inset-4 bg-primary/20 blur-2xl rounded-full" />
                        <div className="relative flex h-16 w-16 items-center justify-center rounded-2xl bg-primary text-primary-foreground shadow-2xl shadow-primary/40">
                          <Bot className="h-8 w-8" />
                        </div>
                      </div>
                      <div className="space-y-4">
                        <h2 className="text-3xl font-black tracking-tight">
                          How can I assist your research?
                        </h2>
                        <p className="text-muted-foreground text-sm leading-relaxed max-w-md">
                          Query your knowledge base with verifiable grounding.
                          {selectedDoc
                            ? ` Analysis is currently focused on ${toDocName(selectedDoc)}.`
                            : " Select a source to narrow the scope of retrieval."}
                        </p>
                      </div>
                      <div className="grid w-full gap-3 pt-4 sm:grid-cols-3">
                        {quickPrompts.map((prompt) => (
                          <button
                            key={prompt}
                            onClick={() => submitQuestion(prompt)}
                            disabled={isThinking}
                            className="glass-card flex items-center justify-between px-4 py-3 rounded-xl text-left text-xs font-bold transition-all hover:translate-y-[-2px]"
                          >
                            {prompt}
                            <ChevronRight className="h-3 w-3 opacity-30" />
                          </button>
                        ))}
                      </div>
                    </div>
                  ) : (
                    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6">
                      {messages.map((msg) => (
                        <div
                          key={msg.id}
                          className={cn(
                            "group flex w-full flex-col gap-2",
                            msg.role === "user" ? "items-end" : "items-start",
                          )}
                        >
                          <div className="flex items-center gap-2 px-1">
                            <span className="text-[10px] font-black uppercase tracking-widest text-muted-foreground/50">
                              {msg.role === "user"
                                ? "Researcher"
                                : "Intelligence Engine"}
                            </span>
                          </div>
                          <div
                            className={cn(
                              "max-w-[90%] rounded-2xl px-5 py-3.5 text-sm leading-relaxed shadow-sm transition-all",
                              msg.role === "user"
                                ? "bg-primary text-primary-foreground border border-primary-foreground/10"
                                : "glass-card bg-card/60",
                            )}
                          >
                            <p className="whitespace-pre-wrap">{msg.text}</p>

                            {msg.metrics && msg.role === "assistant" && (
                              <div className="mt-4 flex flex-wrap gap-2 border-t border-border/40 pt-3">
                                <div className="flex items-center gap-1.5 rounded-full bg-emerald-500/10 px-2.5 py-1 text-[10px] font-bold text-emerald-600 border border-emerald-500/10">
                                  <CheckCircle2 className="h-3 w-3" />
                                  {(msg.metrics.confidence * 100).toFixed(0)}%
                                  Confidence
                                </div>
                                <div className="flex items-center gap-1.5 rounded-full bg-primary/10 px-2.5 py-1 text-[10px] font-bold text-primary border border-primary/10">
                                  Grounded:{" "}
                                  {(msg.metrics.groundedness * 100).toFixed(0)}%
                                </div>
                                <div className="flex items-center gap-1.5 rounded-full bg-muted px-2.5 py-1 text-[10px] font-bold text-muted-foreground border border-border/50">
                                  {msg.metrics.latency}ms
                                </div>
                              </div>
                            )}

                            {msg.citations && msg.citations.length > 0 && (
                              <div className="mt-4 space-y-2">
                                <span className="text-[10px] font-black uppercase tracking-widest text-muted-foreground/50 mb-1 block">
                                  Citations
                                </span>
                                {msg.citations.map((cit, idx) => (
                                  <div
                                    key={idx}
                                    className="rounded-lg border border-border/50 bg-muted/30 p-3 text-[11px] leading-relaxed transition-colors hover:bg-muted/50"
                                  >
                                    <div className="flex items-center gap-2 mb-1.5 font-bold text-foreground/70">
                                      <FileText className="h-3 w-3 text-primary" />
                                      {cit.source_uri.split(/[/\\]/).pop()}
                                    </div>
                                    <p className="italic text-muted-foreground line-clamp-2">
                                      "...{cit.snippet}..."
                                    </p>
                                  </div>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}

                      {isThinking && (
                        <div className="flex items-center gap-4 py-4 animate-pulse">
                          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary/10 text-primary">
                            <Bot className="h-5 w-5" />
                          </div>
                          <div className="space-y-2">
                            <div className="h-2 w-48 bg-muted rounded-full overflow-hidden">
                              <div className="h-full w-1/3 bg-primary animate-[shimmer_2s_infinite]" />
                            </div>
                            <p className="text-[10px] font-bold uppercase tracking-widest text-muted-foreground">
                              Synthesizing evidence...
                            </p>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                <div className="w-full max-w-4xl px-6 pb-8 pt-2">
                  <div className="relative group">
                    <div className="absolute -inset-1 bg-gradient-to-r from-primary/20 to-blue-500/20 blur opacity-0 group-focus-within:opacity-100 transition-opacity" />
                    <form
                      onSubmit={handleSendMessage}
                      className="relative flex items-center gap-3 rounded-[2rem] border border-border/60 bg-card/80 backdrop-blur-xl p-2 pr-4 shadow-xl shadow-black/5"
                    >
                      <input
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder={
                          selectedDoc
                            ? `Search inside ${toDocName(selectedDoc)}...`
                            : "Request global research analysis..."
                        }
                        className="flex-1 bg-transparent px-4 py-3 text-sm font-medium outline-none placeholder:text-muted-foreground/50"
                      />
                      <button
                        type="submit"
                        disabled={!input.trim() || isThinking}
                        className="flex h-10 w-10 items-center justify-center rounded-full bg-primary text-primary-foreground transition-all hover:scale-110 active:scale-95 disabled:scale-100 disabled:opacity-40"
                      >
                        <Send className="h-4 w-4" />
                      </button>
                    </form>
                  </div>
                </div>
              </motion.div>
            ) : (
              <motion.div
                key="extract"
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="grid h-full lg:grid-cols-[1fr_1.5fr] overflow-hidden"
              >
                <div className="border-r border-border/40 p-8 overflow-y-auto space-y-10">
                  <div className="space-y-4">
                    <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-500/10 text-amber-500">
                      <FileJson className="h-6 w-6" />
                    </div>
                    <div className="space-y-2">
                      <h2 className="text-2xl font-black tracking-tight">
                        Structured Extraction
                      </h2>
                      <p className="text-sm text-muted-foreground leading-relaxed">
                        Execute heuristic-driven extraction using verified
                        structural templates. Target unstructured blocks and
                        format for enterprise pipelines.
                      </p>
                    </div>
                  </div>

                  {!selectedDoc ? (
                    <div className="flex flex-col items-center justify-center gap-4 rounded-[2rem] border-2 border-dashed border-border/60 bg-muted/10 p-10 text-center">
                      <AlertCircle className="h-8 w-8 text-muted-foreground/30" />
                      <div className="space-y-1">
                        <p className="text-sm font-bold text-muted-foreground">
                          Source Unavailable
                        </p>
                        <p className="text-xs text-muted-foreground/60 max-w-[200px]">
                          Select a document from the collection to initialize
                          extraction.
                        </p>
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-6">
                      <div className="glass-card p-6 rounded-3xl space-y-4 border-amber-500/20 bg-amber-500/5">
                        <div>
                          <label className="text-[10px] font-black uppercase tracking-widest text-amber-600 block mb-2">
                            Target Document
                          </label>
                          <div className="flex items-center gap-3 rounded-xl bg-card border border-border/50 p-4">
                            <FileText className="h-5 w-5 text-primary" />
                            <div className="min-w-0">
                              <p className="truncate text-sm font-bold">
                                {toDocName(selectedDoc)}
                              </p>
                              <p className="text-[10px] font-medium text-muted-foreground uppercase">
                                {selectedDoc.doc_type}
                              </p>
                            </div>
                          </div>
                        </div>

                        <div className="space-y-3">
                          <label className="text-[10px] font-black uppercase tracking-widest text-muted-foreground block">
                            Select Schema Template
                          </label>
                          <select
                            value={extractSchema}
                            onChange={(e) => setExtractSchema(e.target.value)}
                            className="w-full bg-card rounded-xl border border-border/50 p-4 text-sm font-bold outline-none focus:ring-2 focus:ring-primary/20 appearance-none cursor-pointer"
                          >
                            <option value="policy_fields_v1">
                              Corporate Policy v1
                            </option>
                            <option value="entities_v1">
                              Legal Entity Manifest
                            </option>
                            <option value="table_v1">
                              Tabular Data Matrix
                            </option>
                          </select>
                        </div>

                        <button
                          onClick={handleExtract}
                          disabled={isExtracting}
                          className="w-full flex items-center justify-center gap-2 rounded-2xl bg-primary py-4 text-sm font-black text-primary-foreground shadow-xl shadow-primary/20 transition-all hover:translate-y-[-2px] hover:shadow-2xl disabled:opacity-50"
                        >
                          {isExtracting ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            <Sparkles className="h-4 w-4" />
                          )}
                          {isExtracting
                            ? "EXECUTING PIPELINE..."
                            : "INITIALIZE EXTRACTION"}
                        </button>
                      </div>
                    </div>
                  )}
                </div>

                <div className="bg-zinc-950 p-8 overflow-y-auto">
                  <div className="flex items-center justify-between mb-6">
                    <div className="flex items-center gap-3">
                      <div className="h-2 w-2 rounded-full bg-emerald-500" />
                      <span className="text-[10px] font-black uppercase tracking-[0.2em] text-zinc-500">
                        Pipeline Output
                      </span>
                    </div>
                    {extractResult && (
                      <div
                        className={cn(
                          "rounded-full px-3 py-1 text-[10px] font-black uppercase tracking-widest",
                          extractResult.validation_status === "valid"
                            ? "bg-emerald-500/10 text-emerald-500 border border-emerald-500/20"
                            : "bg-amber-500/10 text-amber-500 border border-amber-500/20",
                        )}
                      >
                        {extractResult.validation_status}
                      </div>
                    )}
                  </div>

                  {!extractResult ? (
                    <div className="flex h-full flex-col items-center justify-center opacity-20 text-center">
                      <FileJson className="h-20 w-20 text-zinc-700 mb-4" />
                      <p className="font-mono text-zinc-600 uppercase tracking-widest text-xs">
                        Waiting for extraction signal...
                      </p>
                    </div>
                  ) : (
                    <div className="group relative rounded-2xl border border-zinc-800 bg-zinc-900/50 p-6 font-mono text-xs leading-relaxed transition-all hover:bg-zinc-900">
                      <div className="absolute right-4 top-4 opacity-0 group-hover:opacity-100 transition-opacity">
                        <button className="text-[10px] font-bold uppercase tracking-widest text-zinc-500 hover:text-zinc-300">
                          Copy Payload
                        </button>
                      </div>
                      <pre className="text-zinc-300">
                        {JSON.stringify(extractResult.json_payload, null, 2)}
                      </pre>
                    </div>
                  )}
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </main>
    </div>
  );
}
