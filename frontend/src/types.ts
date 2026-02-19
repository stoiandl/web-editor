/** API response types matching the backend schemas. */

export interface DocumentUploadResponse {
  document_id: string;
  page_count: number;
  message: string;
}

export interface PageMarkdown {
  page_number: number;
  markdown: string;
}

export interface DocumentContent {
  document_id: string;
  page_count: number;
  pages: PageMarkdown[];
  full_markdown: string;
}

export type ErrorCategory = "grammar" | "spelling" | "style" | "consistency";
export type ErrorSeverity = "info" | "warning" | "error";

export interface DocumentError {
  id: string;
  category: ErrorCategory;
  severity: ErrorSeverity;
  message: string;
  suggestion: string | null;
  text: string;
  offset_start: number;
  offset_end: number;
  page_number: number | null;
}

export interface ReviewResponse {
  document_id: string;
  errors: DocumentError[];
  summary: string;
}
