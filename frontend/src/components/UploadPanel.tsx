import { uploadDocument } from "../api";
import { useCallback, useState } from "react";
import { Upload, FileText, Loader2 } from "lucide-react";

interface UploadPanelProps {
  onUploaded: (documentId: string) => void;
  loading: boolean;
  setLoading: (v: boolean) => void;
}

export default function UploadPanel({
  onUploaded,
  loading,
  setLoading,
}: UploadPanelProps) {
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleFile = useCallback(
    async (file: File) => {
      if (!file.name.toLowerCase().endsWith(".pdf")) {
        setError("Only PDF files are supported.");
        return;
      }
      setError(null);
      setLoading(true);
      try {
        const res = await uploadDocument(file);
        onUploaded(res.document_id);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Upload failed.");
      } finally {
        setLoading(false);
      }
    },
    [onUploaded, setLoading],
  );

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  const onFileInput = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) handleFile(file);
    },
    [handleFile],
  );

  return (
    <div className="flex flex-col items-center justify-center h-full min-h-[60vh] p-8">
      <div className="max-w-lg w-full text-center">
        <FileText className="w-16 h-16 text-gray-300 mx-auto mb-6" />

        <h1 className="text-2xl font-semibold text-gray-800 mb-2">
          Document Review Editor
        </h1>
        <p className="text-gray-500 mb-8">
          Upload a PDF to extract its content, run AI-powered review, and edit
          inline.
        </p>

        <label
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          className={`
            flex flex-col items-center justify-center w-full h-48
            border-2 border-dashed rounded-xl cursor-pointer
            transition-colors duration-200
            ${
              dragOver
                ? "border-blue-400 bg-blue-50"
                : "border-gray-300 hover:border-gray-400 bg-white"
            }
            ${loading ? "pointer-events-none opacity-60" : ""}
          `}
        >
          {loading ? (
            <>
              <Loader2 className="w-10 h-10 text-blue-500 animate-spin mb-3" />
              <span className="text-sm text-gray-500">
                Uploading and extracting...
              </span>
            </>
          ) : (
            <>
              <Upload className="w-10 h-10 text-gray-400 mb-3" />
              <span className="text-sm font-medium text-gray-600">
                Drop a PDF here or click to browse
              </span>
              <span className="text-xs text-gray-400 mt-1">
                PDF files up to 50 MB
              </span>
            </>
          )}
          <input
            type="file"
            accept=".pdf"
            onChange={onFileInput}
            className="hidden"
            disabled={loading}
          />
        </label>

        {error && (
          <p className="mt-4 text-sm text-red-600 bg-red-50 rounded-lg px-4 py-2">
            {error}
          </p>
        )}
      </div>
    </div>
  );
}
