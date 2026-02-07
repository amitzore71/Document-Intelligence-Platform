"use client";

import { motion } from "framer-motion";
import {
  ArrowRight,
  Bot,
  CheckCircle2,
  FileJson,
  FileText,
  Globe,
  Layers3,
  ShieldCheck,
  Sparkles,
  Zap,
} from "lucide-react";
import Link from "next/link";

const stats = [
  { label: "Avg Retrieval Latency", value: "< 1.5s" },
  { label: "Extraction Accuracy", value: "99.9%" },
  { label: "Document Types", value: "PDF, DOCX, MD" },
];

const workflows = [
  {
    title: "Intelligent Ingest",
    description:
      "Seamlessly index high-stakes documents. Our pipeline chunks and vectors data with structural awareness.",
    icon: <Layers3 className="h-6 w-6" />,
  },
  {
    title: "Grounded Chat",
    description:
      "Query your knowledge base with zero hallucinations. Every answer is anchored by verifiable citations.",
    icon: <Bot className="h-6 w-6" />,
  },
  {
    title: "Schema Extraction",
    description:
      "Transform unstructured prose into production-ready JSON. Ideal for automation and downstream analysis.",
    icon: <FileJson className="h-6 w-6" />,
  },
];

const features = [
  {
    title: "Evidence-Backing",
    description:
      "Confidence signals and direct source snippets ensure every response is traceable back to the truth.",
    icon: <CheckCircle2 className="h-5 w-5" />,
  },
  {
    title: "Provider Agnostic",
    description:
      "Dynamic model routing between Anthropic, OpenAI, and Gemini tailored to your specific task requirements.",
    icon: <Globe className="h-5 w-5" />,
  },
  {
    title: "SOC2 Compliance-Ready",
    description:
      "Isolated data boundaries, role-based access control, and complete audit logs for enterprise security.",
    icon: <ShieldCheck className="h-5 w-5" />,
  },
  {
    title: "API First",
    description:
      "Everything you see in the dashboard is available via high-throughput REST endpoints for your apps.",
    icon: <Zap className="h-5 w-5" />,
  },
];

const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
    },
  },
};

const itemVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

export default function LandingPage() {
  return (
    <div className="relative min-h-screen selection:bg-primary/30">
      <header className="fixed top-0 z-50 w-full border-b border-border/40 bg-background/60 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
          <Link href="/" className="flex items-center gap-3 group">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-lg shadow-primary/20 transition-transform group-hover:scale-110">
              <Sparkles className="h-5 w-5" />
            </div>
            <div className="flex flex-col">
              <span className="text-sm font-bold tracking-tight">DocIntel</span>
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground font-medium">
                Enterprise AI
              </span>
            </div>
          </Link>
          <div className="hidden md:flex flex-1" />

          <Link
            href="/dashboard"
            className="inline-flex h-10 items-center gap-2 rounded-full bg-primary px-6 text-sm font-semibold text-primary-foreground transition-all hover:scale-105 hover:shadow-lg hover:shadow-primary/20 active:scale-95"
          >
            Launch Console <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 pt-32 pb-24">
        {/* Hero Section */}
        <section className="relative">
          <div className="grid gap-12 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
            <motion.div
              initial={{ opacity: 0, x: -30 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.6 }}
              className="space-y-8"
            >
              <h1 className="text-5xl font-black tracking-tight sm:text-7xl">
                Unstructured data,
                <br />
                <span className="text-gradient">Structured results.</span>
              </h1>

              <p className="max-w-xl text-lg text-muted-foreground leading-relaxed">
                A specialized workspace to search, interrogate, and extract
                structured data from your enterprise documents with
                production-grade reliability.
              </p>

              <div className="flex flex-wrap gap-4">
                <Link
                  href="/dashboard"
                  className="inline-flex h-12 items-center gap-2 rounded-xl bg-primary px-8 text-sm font-bold text-primary-foreground shadow-xl shadow-primary/20 transition-all hover:translate-y-[-2px] hover:shadow-2xl"
                >
                  Enter console
                </Link>
              </div>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.8, delay: 0.2 }}
              className="relative"
            >
              <div className="absolute -inset-4 bg-gradient-to-tr from-primary/20 to-cyan-500/20 blur-2xl opacity-50" />
              <div className="glass-card relative aspect-[4/3] rounded-[2rem] overflow-hidden p-2">
                <div className="h-full w-full rounded-[1.5rem] bg-zinc-950/90 p-6 font-mono text-xs text-zinc-400">
                  <div className="flex items-center gap-2 mb-6 border-b border-zinc-800 pb-4">
                    <div className="h-3 w-3 rounded-full bg-red-500/20 border border-red-500/50" />
                    <div className="h-3 w-3 rounded-full bg-amber-500/20 border border-amber-500/50" />
                    <div className="h-3 w-3 rounded-full bg-emerald-500/20 border border-emerald-500/50" />
                    <span className="ml-2 text-zinc-500">
                      query-terminal — bash — 80x24
                    </span>
                  </div>
                  <div className="space-y-4">
                    <p className="text-emerald-400">
                      $ docintel extract --schema policy_v1 --input
                      legal_notice.pdf
                    </p>
                    <p className="text-zinc-500">
                      {"//"} Analysing document structure...
                    </p>
                    <p className="text-zinc-500">
                      {"//"} Applying grounding model (Claude 3.5 Sonnet)...
                    </p>
                    <div className="bg-zinc-900/50 p-3 rounded-lg border border-zinc-800">
                      <pre className="text-blue-400">
                        {`{
  "entity": "Global Tech Corp",
  "contract_value": "$2,400,000",
  "renew_date": "2025-09-12",
  "confidence": 0.998
}`}
                      </pre>
                    </div>
                    <p className="text-emerald-400 animate-pulse">_</p>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        </section>

        {/* Workflow Section */}
        <section id="workflow" className="mt-40 space-y-16">
          <div className="text-center space-y-4">
            <h2 className="text-3xl font-bold sm:text-5xl">
              Engineered for accuracy
            </h2>
            <p className="text-muted-foreground max-w-2xl mx-auto">
              We've refined the RAG pipeline to eliminate hallucination,
              focusing on structural integrity and verifiable evidence.
            </p>
          </div>

          <motion.div
            variants={containerVariants}
            initial="hidden"
            whileInView="visible"
            viewport={{ once: true }}
            className="grid gap-6 md:grid-cols-3"
          >
            {workflows.map((step, idx) => (
              <motion.article
                key={step.title}
                variants={itemVariants}
                className="glass-card flex flex-col p-8 rounded-[2rem]"
              >
                <div className="mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary/10 text-primary group-hover:bg-primary group-hover:text-primary-foreground transition-all">
                  {step.icon}
                </div>
                <h3 className="text-2xl font-bold mb-3">{step.title}</h3>
                <p className="text-muted-foreground text-sm leading-relaxed">
                  {step.description}
                </p>
              </motion.article>
            ))}
          </motion.div>
        </section>

        {/* Features Grid */}
        <section id="features" className="mt-40">
          <div className="section-shell">
            <div className="grid gap-12 lg:grid-cols-[1fr_1.5fr]">
              <div className="space-y-6">
                <h2 className="text-3xl font-bold sm:text-5xl leading-tight">
                  Built for the modern enterprise stack
                </h2>
                <p className="text-muted-foreground">
                  Stop settling for black-box AI. Get the observability and
                  control you need to put LLMs into production confidently.
                </p>
                <ul className="space-y-4">
                  {features.map((f) => (
                    <li key={f.title} className="flex gap-4">
                      <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary">
                        {f.icon}
                      </div>
                      <div>
                        <div className="text-sm font-bold">{f.title}</div>
                        <div className="text-xs text-muted-foreground">
                          {f.description}
                        </div>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="glass-card p-6 rounded-3xl space-y-4">
                  <div className="flex items-center gap-2 font-bold text-sm">
                    <FileText className="h-4 w-4 text-primary" />
                    Source Grounding
                  </div>
                  <div className="space-y-2">
                    <div className="h-2 w-full bg-muted rounded-full overflow-hidden">
                      <div className="h-full w-[85%] bg-primary" />
                    </div>
                    <p className="text-[10px] text-muted-foreground uppercase font-bold">
                      85% reduction in hallucination
                    </p>
                  </div>
                  <p className="text-xs text-muted-foreground italic">
                    "DocIntel changed how we process legal contracts. The
                    citations make verification instant."
                  </p>
                </div>

                <div className="glass-card p-6 rounded-3xl mt-8 sm:mt-12 space-y-4">
                  <div className="flex items-center gap-2 font-bold text-sm">
                    <ShieldCheck className="h-4 w-4 text-emerald-500" />
                    Security First
                  </div>
                  <div className="flex -space-x-2">
                    {[1, 2, 3, 4].map((i) => (
                      <div
                        key={i}
                        className="h-8 w-8 rounded-full border-2 border-background bg-muted flex items-center justify-center text-[10px] font-bold"
                      >
                        {String.fromCharCode(64 + i)}
                      </div>
                    ))}
                  </div>
                  <p className="text-xs text-muted-foreground uppercase font-bold">
                    Encrypted at rest & in transit
                  </p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* CTA */}
        <section className="mt-40 text-center relative overflow-hidden rounded-[3rem] bg-zinc-900 px-6 py-24 text-white">
          <div className="absolute inset-0 bg-mesh opacity-10" />
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            className="relative z-10 space-y-8"
          >
            <h2 className="text-4xl font-bold sm:text-6xl tracking-tight">
              Ready to start?
            </h2>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link
                href="/dashboard"
                className="inline-flex h-14 items-center gap-2 rounded-full bg-white px-10 text-sm font-bold text-black transition-all hover:scale-105 active:scale-95"
              >
                Open Dashboard
              </Link>
            </div>
          </motion.div>
        </section>
      </main>

      <footer className="border-t border-border/40 py-12 px-6">
        <div className="mx-auto max-w-7xl flex flex-col md:flex-row justify-between items-center gap-6">
          <div className="flex items-center gap-3">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-zinc-900 text-white">
              <Sparkles className="h-4 w-4" />
            </div>
            <span className="text-sm font-bold antialiased">DocIntel</span>
          </div>
          <div className="text-xs text-muted-foreground flex gap-8">
            <span>© 2026 DocIntel AI Inc.</span>
            <Link href="#" className="hover:text-foreground">
              Privacy
            </Link>
            <Link href="#" className="hover:text-foreground">
              Security
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
