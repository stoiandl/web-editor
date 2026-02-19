import type { DocumentError, ErrorCategory } from "../types";
import {
  AlertTriangle,
  AlertCircle,
  Info,
  Check,
  X,
  ChevronDown,
  ChevronUp,
} from "lucide-react";
import { useState } from "react";

interface ReviewSidebarProps {
  errors: DocumentError[];
  summary: string;
  activeErrorId: string | null;
  onErrorClick: (errorId: string) => void;
  onApplySuggestion: (error: DocumentError) => void;
  onDismissError: (errorId: string) => void;
}

const CATEGORY_CONFIG: Record<
  ErrorCategory,
  { label: string; color: string; bgColor: string; borderColor: string }
> = {
  grammar: {
    label: "Grammar",
    color: "text-red-700",
    bgColor: "bg-red-50",
    borderColor: "border-red-200",
  },
  spelling: {
    label: "Spelling",
    color: "text-red-700",
    bgColor: "bg-red-50",
    borderColor: "border-red-200",
  },
  style: {
    label: "Style",
    color: "text-amber-700",
    bgColor: "bg-amber-50",
    borderColor: "border-amber-200",
  },
  consistency: {
    label: "Consistency",
    color: "text-blue-700",
    bgColor: "bg-blue-50",
    borderColor: "border-blue-200",
  },
};

function SeverityIcon({ severity }: { severity: string }) {
  switch (severity) {
    case "error":
      return <AlertCircle className="w-4 h-4 text-red-500 flex-shrink-0" />;
    case "warning":
      return <AlertTriangle className="w-4 h-4 text-amber-500 flex-shrink-0" />;
    default:
      return <Info className="w-4 h-4 text-blue-500 flex-shrink-0" />;
  }
}

function ErrorCard({
  error,
  isActive,
  onClick,
  onApply,
  onDismiss,
}: {
  error: DocumentError;
  isActive: boolean;
  onClick: () => void;
  onApply: () => void;
  onDismiss: () => void;
}) {
  const config = CATEGORY_CONFIG[error.category];
  const [expanded, setExpanded] = useState(false);

  return (
    <div
      onClick={onClick}
      className={`
        rounded-lg border p-3 cursor-pointer transition-all duration-150
        ${isActive ? `${config.bgColor} ${config.borderColor} shadow-sm ring-1 ring-${config.borderColor}` : "bg-white border-gray-200 hover:border-gray-300 hover:shadow-sm"}
      `}
    >
      {/* Header */}
      <div className="flex items-start gap-2">
        <SeverityIcon severity={error.severity} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-1.5 mb-1">
            <span
              className={`text-xs font-medium px-1.5 py-0.5 rounded ${config.bgColor} ${config.color}`}
            >
              {config.label}
            </span>
          </div>
          <p className="text-sm text-gray-800 leading-snug">{error.message}</p>
        </div>
        <button
          onClick={(e) => {
            e.stopPropagation();
            setExpanded(!expanded);
          }}
          className="p-0.5 text-gray-400 hover:text-gray-600"
        >
          {expanded ? (
            <ChevronUp className="w-4 h-4" />
          ) : (
            <ChevronDown className="w-4 h-4" />
          )}
        </button>
      </div>

      {/* Erroneous text */}
      <div className="mt-2 px-6">
        <code className="text-xs bg-gray-100 text-gray-700 px-1.5 py-0.5 rounded break-all">
          {error.text}
        </code>
      </div>

      {/* Expanded details */}
      {expanded && error.suggestion && (
        <div className="mt-2 px-6">
          <p className="text-xs text-gray-500 mb-1">Suggestion:</p>
          <code className="text-xs bg-green-50 text-green-800 px-1.5 py-0.5 rounded break-all">
            {error.suggestion}
          </code>
        </div>
      )}

      {/* Actions */}
      <div className="mt-2 px-6 flex items-center gap-2">
        {error.suggestion && (
          <button
            onClick={(e) => {
              e.stopPropagation();
              onApply();
            }}
            className="inline-flex items-center gap-1 text-xs font-medium text-green-700 hover:text-green-800 bg-green-50 hover:bg-green-100 px-2 py-1 rounded transition-colors"
          >
            <Check className="w-3 h-3" />
            Apply
          </button>
        )}
        <button
          onClick={(e) => {
            e.stopPropagation();
            onDismiss();
          }}
          className="inline-flex items-center gap-1 text-xs font-medium text-gray-500 hover:text-gray-700 bg-gray-50 hover:bg-gray-100 px-2 py-1 rounded transition-colors"
        >
          <X className="w-3 h-3" />
          Dismiss
        </button>
      </div>
    </div>
  );
}

export default function ReviewSidebar({
  errors,
  summary,
  activeErrorId,
  onErrorClick,
  onApplySuggestion,
  onDismissError,
}: ReviewSidebarProps) {
  const grammarCount = errors.filter(
    (e) => e.category === "grammar" || e.category === "spelling",
  ).length;
  const styleCount = errors.filter((e) => e.category === "style").length;
  const consistencyCount = errors.filter(
    (e) => e.category === "consistency",
  ).length;

  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-gray-200 bg-white">
        <h2 className="text-sm font-semibold text-gray-700 mb-2">
          Review Results
        </h2>
        <p className="text-xs text-gray-500 mb-3">{summary}</p>

        {/* Category counts */}
        <div className="flex gap-2 flex-wrap">
          {grammarCount > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-red-50 text-red-700 font-medium">
              {grammarCount} grammar
            </span>
          )}
          {styleCount > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-amber-50 text-amber-700 font-medium">
              {styleCount} style
            </span>
          )}
          {consistencyCount > 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 font-medium">
              {consistencyCount} consistency
            </span>
          )}
          {errors.length === 0 && (
            <span className="text-xs px-2 py-0.5 rounded-full bg-green-50 text-green-700 font-medium">
              No issues found
            </span>
          )}
        </div>
      </div>

      {/* Error cards */}
      <div className="flex-1 overflow-y-auto p-3 space-y-2 review-sidebar">
        {errors.map((error) => (
          <ErrorCard
            key={error.id}
            error={error}
            isActive={activeErrorId === error.id}
            onClick={() => onErrorClick(error.id)}
            onApply={() => onApplySuggestion(error)}
            onDismiss={() => onDismissError(error.id)}
          />
        ))}
      </div>
    </div>
  );
}
