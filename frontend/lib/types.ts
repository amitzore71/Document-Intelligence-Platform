export type Citation = {
  chunk_id: string;
  document_id: string;
  source_uri: string;
  snippet: string;
  page?: number;
  section?: string;
};

export type RagResponse = {
  query_id: string;
  answer: string;
  citations: Citation[];
  confidence: number;
  groundedness: number;
  latency_ms: number;
  cache_hit: boolean;
};

export type ExtractResponse = {
  extraction_id: string;
  json_payload: Record<string, unknown>;
  validation_status: "valid" | "repaired" | "failed";
  field_citations: Array<{ field: string; citation: Citation }>;
  retries: number;
};

export type EvalMetrics = {
  start_date: string;
  end_date: string;
  retrieval_precision_at_k: number;
  groundedness: number;
  p95_latency_ms: number;
  cost_per_100_queries_usd: number;
  sample_size: number;
};
