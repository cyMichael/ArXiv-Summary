export interface CategoryGroup {
  group: string;
  categories: { code: string; name: string }[];
}

export interface ProviderInfo {
  name: string;
  label: string;
  available: boolean;
  default: boolean;
  models: string[];
  note?: string | null;
}

export interface PerPaper {
  summary: string;
  contribution: string;
  why_it_matters: string;
}

export interface Paper {
  id?: number;
  arxiv_id: string;
  title: string;
  authors: string[];
  abstract: string;
  categories: string[];
  published: string;
  pdf_url: string;
  abs_url: string;
  per_paper?: PerPaper | null;
}

export interface RunSummary {
  id: number;
  created_at: string;
  categories: string[];
  date_start: string;
  date_end: string;
  max_results: number;
  paper_count: number;
  status: string;
}

export type OutputKind = "summary" | "review";

export interface OutputRecord {
  id: number;
  run_id: number;
  kind: OutputKind;
  provider: string;
  model: string;
  content?: Record<string, any> | null;
  status: string;
  error?: string | null;
  created_at: string;
  has_tex: boolean;
  has_pdf: boolean;
  has_bib: boolean;
}

export interface FetchResponse {
  run: RunSummary;
  papers: Paper[];
}

export interface RunDetail {
  run: RunSummary;
  papers: Paper[];
  outputs: OutputRecord[];
}

export interface ProgressEvent {
  stage: string;
  current?: number;
  total?: number;
  message: string;
}
