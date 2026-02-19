import { useState, useRef, useCallback } from "react";
import type { DocumentError, ReviewResponse } from "./types";
import { getDocument, reviewDocument } from "./api";
import UploadPanel from "./components/UploadPanel";
import DocumentEditor, {
  type EditorHandle,
} from "./components/DocumentEditor";
import ReviewSidebar from "./components/ReviewSidebar";
import Toolbar from "./components/Toolbar";

type AppState = "upload" | "editor";

export default function App() {
  const [state, setState] = useState<AppState>("upload");
  const [uploading, setUploading] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [documentId, setDocumentId] = useState<string | null>(null);
  const [markdown, setMarkdown] = useState("");
  const [review, setReview] = useState<ReviewResponse | null>(null);
  const [errors, setErrors] = useState<DocumentError[]>([]);
  const [activeErrorId, setActiveErrorId] = useState<string | null>(null);
  const editorRef = useRef<EditorHandle>(null);

  // After upload, fetch document content and enter editor
  const handleUploaded = useCallback(async (docId: string) => {
    setDocumentId(docId);
    try {
      const doc = await getDocument(docId);
      setMarkdown(doc.full_markdown);
      setState("editor");
    } catch (err) {
      console.error("Failed to fetch document:", err);
    }
  }, []);

  // Run review
  const handleReview = useCallback(async () => {
    if (!documentId) return;
    setReviewing(true);
    setActiveErrorId(null);

    try {
      // Clear previous highlights
      editorRef.current?.clearHighlights();

      const result = await reviewDocument(documentId);
      setReview(result);
      setErrors(result.errors);

      // Apply highlights after a brief delay for the state to settle
      setTimeout(() => {
        editorRef.current?.applyHighlights(result.errors);
      }, 100);
    } catch (err) {
      console.error("Review failed:", err);
    } finally {
      setReviewing(false);
    }
  }, [documentId]);

  // Click error card → scroll to highlight
  const handleErrorClick = useCallback((errorId: string) => {
    setActiveErrorId(errorId);
    editorRef.current?.scrollToError(errorId);
  }, []);

  // Apply suggestion
  const handleApplySuggestion = useCallback(
    (error: DocumentError) => {
      editorRef.current?.applySuggestion(error);
      // Remove the error from the list
      setErrors((prev) => prev.filter((e) => e.id !== error.id));
      if (activeErrorId === error.id) setActiveErrorId(null);
    },
    [activeErrorId],
  );

  // Dismiss error
  const handleDismissError = useCallback(
    (errorId: string) => {
      editorRef.current?.removeHighlight(errorId);
      setErrors((prev) => prev.filter((e) => e.id !== errorId));
      if (activeErrorId === errorId) setActiveErrorId(null);
    },
    [activeErrorId],
  );

  // Download edited document as text file
  const handleDownload = useCallback(() => {
    const text = editorRef.current?.getText() ?? "";
    const blob = new Blob([text], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${documentId ?? "document"}-reviewed.md`;
    a.click();
    URL.revokeObjectURL(url);
  }, [documentId]);

  // Reset to upload state
  const handleNewDocument = useCallback(() => {
    setState("upload");
    setDocumentId(null);
    setMarkdown("");
    setReview(null);
    setErrors([]);
    setActiveErrorId(null);
  }, []);

  if (state === "upload") {
    return (
      <div className="min-h-screen bg-gray-50">
        <UploadPanel
          onUploaded={handleUploaded}
          loading={uploading}
          setLoading={setUploading}
        />
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col bg-gray-50">
      <Toolbar
        documentId={documentId}
        reviewing={reviewing}
        hasReview={review !== null}
        onReview={handleReview}
        onDownload={handleDownload}
        onNewDocument={handleNewDocument}
      />

      <div className="flex-1 flex overflow-hidden">
        {/* Editor */}
        <div className="flex-1 overflow-auto p-4">
          <DocumentEditor
            ref={editorRef}
            content={markdown}
            onUpdate={() => {
              /* content tracked internally via ref */
            }}
          />
        </div>

        {/* Review sidebar */}
        {review && (
          <div className="w-80 border-l border-gray-200 bg-gray-50 flex-shrink-0 overflow-hidden">
            <ReviewSidebar
              errors={errors}
              summary={review.summary}
              activeErrorId={activeErrorId}
              onErrorClick={handleErrorClick}
              onApplySuggestion={handleApplySuggestion}
              onDismissError={handleDismissError}
            />
          </div>
        )}
      </div>
    </div>
  );
}
