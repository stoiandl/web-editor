/** HTTP client for the document review backend API. */

import type {
  DocumentContent,
  DocumentUploadResponse,
  ReviewResponse,
} from "./types";

const BASE = "/api";

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(res.status, body.detail ?? res.statusText);
  }
  return res.json() as Promise<T>;
}

export async function uploadDocument(
  file: File,
): Promise<DocumentUploadResponse> {
  const form = new FormData();
  form.append("file", file);
  return request<DocumentUploadResponse>(`${BASE}/documents/upload`, {
    method: "POST",
    body: form,
  });
}

export async function getDocument(
  documentId: string,
): Promise<DocumentContent> {
  return request<DocumentContent>(`${BASE}/documents/${documentId}`);
}

export async function reviewDocument(
  documentId: string,
): Promise<ReviewResponse> {
  return request<ReviewResponse>(`${BASE}/documents/${documentId}/review`, {
    method: "POST",
  });
}
