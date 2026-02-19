import { Loader2 } from "lucide-react";

interface ToolbarProps {
  documentId: string | null;
  reviewing: boolean;
  hasReview: boolean;
  onReview: () => void;
  onDownload: () => void;
  onNewDocument: () => void;
}

export default function Toolbar({
  documentId,
  reviewing,
  hasReview,
  onReview,
  onDownload,
  onNewDocument,
}: ToolbarProps) {
  return (
    <header className="h-14 px-4 border-b border-gray-200 bg-white flex items-center justify-between flex-shrink-0">
      <div className="flex items-center gap-3">
        <h1 className="text-base font-semibold text-gray-800 select-none">
          📝 Document Review
        </h1>
        {documentId && (
          <span className="text-xs text-gray-400 font-mono">
            {documentId}
          </span>
        )}
      </div>

      <div className="flex items-center gap-2">
        {documentId && (
          <>
            <button
              onClick={onReview}
              disabled={reviewing}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg
                bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed
                transition-colors"
            >
              {reviewing ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Reviewing...
                </>
              ) : (
                <>Review</>
              )}
            </button>

            {hasReview && (
              <button
                onClick={onDownload}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg
                  bg-gray-100 text-gray-700 hover:bg-gray-200 transition-colors"
              >
                Download
              </button>
            )}

            <button
              onClick={onNewDocument}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium rounded-lg
                bg-gray-100 text-gray-700 hover:bg-gray-200 transition-colors"
            >
              New
            </button>
          </>
        )}
      </div>
    </header>
  );
}
