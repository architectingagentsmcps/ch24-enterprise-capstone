export interface Source {
  id: string; title: string; domain_id: string; objective_ids: string[];
  file: string; topic: string; kind: string; next_id: string | null;
  answer: string | null; text: string; source_sha256: string;
  revision: number; authorship: string; review_status: string;
  reviewed_at: string | null; source_references: string[];
}
export interface Corpus {
  metadata: {
    exam_version: string; corpus_version: string; corpus_sha256: string;
    coverage_status: string; independent_review: boolean;
    domains: {id: string; name: string; weight: number}[];
  };
  documents: Source[];
}
export interface Learning {
  sections: {id: string; title: string; text: string}[];
  questions: {id: string; question: string; options: string[]}[];
}
export interface Comparison {
  id: string; scenario: string; question: string; limitations: string[];
  results: {
    candidate: string; mode: string; status: string; reason_code: string; steps: number;
    reads: number; goal_met: boolean; answer: string | null;
    citation: {document_id: string; source_sha256: string; start: number; end: number} | null;
    trace: {step: number; operation: string; target: string; status: string; observation?: string | null}[];
  }[];
}
export interface Grade {
  score: number; total: number;
  feedback: {id: string; correct: boolean; correct_option: number; explanation: string}[];
}
export interface CodeFile {name: string; source: string}
export interface OpenAPI {
  paths: Record<string, Record<string, {
    summary?: string; description?: string; responses: Record<string, unknown>;
  }>>;
}
