import { useEditor, EditorContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useEffect, useCallback, useImperativeHandle, forwardRef } from "react";
import { marked } from "marked";
import { ReviewHighlight } from "../extensions/ReviewHighlight";
import type { DocumentError } from "../types";

export interface EditorHandle {
  /** Get the current document as plain text. */
  getText: () => string;
  /** Get the current document as HTML. */
  getHTML: () => string;
  /** Apply review highlights to the document. */
  applyHighlights: (errors: DocumentError[]) => void;
  /** Remove all review highlights. */
  clearHighlights: () => void;
  /** Scroll to and highlight a specific error. */
  scrollToError: (errorId: string) => void;
  /** Apply a suggestion: replace the error text and remove its highlight. */
  applySuggestion: (error: DocumentError) => void;
  /** Remove highlight for a specific error. */
  removeHighlight: (errorId: string) => void;
}

interface DocumentEditorProps {
  content: string;
  onUpdate?: (text: string) => void;
}

/** Convert markdown text to HTML for TipTap using `marked` */
function markdownToHtml(md: string): string {
  return marked.parse(md, { async: false }) as string;
}

const DocumentEditor = forwardRef<EditorHandle, DocumentEditorProps>(
  function DocumentEditor({ content, onUpdate }, ref) {
    const editor = useEditor({
      extensions: [
        StarterKit,
        ReviewHighlight,
      ],
      content: markdownToHtml(content),
      onUpdate: ({ editor: e }) => {
        onUpdate?.(e.getText());
      },
    });

    // Update content when prop changes
    useEffect(() => {
      if (editor && content) {
        editor.commands.setContent(markdownToHtml(content));
      }
    }, [content]); // eslint-disable-line react-hooks/exhaustive-deps

    const applyHighlights = useCallback(
      (errors: DocumentError[]) => {
        if (!editor) return;

        const { doc } = editor.state;

        // Build a plain-text string with a mapping from text offset → ProseMirror position.
        // ProseMirror positions count block boundaries, so we can't just do idx+1.
        const textChunks: string[] = [];
        const posMap: number[] = []; // posMap[textOffset] = pmPos

        doc.descendants((node, pos) => {
          if (node.isText && node.text) {
            const t = node.text;
            for (let i = 0; i < t.length; i++) {
              posMap.push(pos + i);
              textChunks.push(t[i]!);
            }
          } else if (node.isBlock && textChunks.length > 0) {
            // Add a newline between blocks so indexOf works across paragraphs
            posMap.push(-1); // sentinel — not a real position
            textChunks.push("\n");
          }
          return true;
        });

        const fullText = textChunks.join("");

        for (const error of errors) {
          const searchText = error.text;
          if (!searchText) continue;

          // Search for the error text anywhere in the editor's text
          const idx = fullText.indexOf(searchText);
          if (idx === -1) continue;

          const from = posMap[idx];
          const lastPos = posMap[idx + searchText.length - 1];
          if (from == null || from < 0 || lastPos == null) continue;
          const to = lastPos + 1;

          // Validate within document bounds
          if (from < 1 || to > doc.content.size) continue;

          editor
            .chain()
            .setTextSelection({ from, to })
            .setReviewHighlight({
              errorId: error.id,
              category: error.category,
            })
            .run();
        }

        // Deselect
        editor.commands.setTextSelection(0);
      },
      [editor],
    );

    const clearHighlights = useCallback(() => {
      if (!editor) return;
      editor
        .chain()
        .selectAll()
        .unsetReviewHighlight()
        .setTextSelection(0)
        .run();
    }, [editor]);

    const scrollToError = useCallback(
      (errorId: string) => {
        if (!editor) return;

        // Find the mark in the document
        const { doc } = editor.state;
        let targetPos: number | null = null;

        doc.descendants((node, pos) => {
          if (targetPos !== null) return false;
          node.marks.forEach((mark) => {
            if (
              mark.type.name === "reviewHighlight" &&
              mark.attrs.errorId === errorId
            ) {
              targetPos = pos;
            }
          });
          return true;
        });

        if (targetPos !== null) {
          // First remove active class from all highlights
          document
            .querySelectorAll(".review-highlight.active")
            .forEach((el) => el.classList.remove("active"));

          // Add active class to target highlight
          document
            .querySelectorAll(`[data-error-id="${errorId}"]`)
            .forEach((el) => el.classList.add("active"));

          // Scroll into view
          const el = document.querySelector(`[data-error-id="${errorId}"]`);
          el?.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      },
      [editor],
    );

    const applySuggestion = useCallback(
      (error: DocumentError) => {
        if (!editor || !error.suggestion) return;

        // Find the marked text in the document
        const { doc } = editor.state;
        let from: number | null = null;
        let to: number | null = null;

        doc.descendants((node, pos) => {
          if (from !== null) return false;
          node.marks.forEach((mark) => {
            if (
              mark.type.name === "reviewHighlight" &&
              mark.attrs.errorId === error.id
            ) {
              from = pos;
              to = pos + node.nodeSize;
            }
          });
          return true;
        });

        if (from !== null && to !== null) {
          editor
            .chain()
            .setTextSelection({ from, to })
            .deleteSelection()
            .insertContent(error.suggestion)
            .run();
        }
      },
      [editor],
    );

    const removeHighlight = useCallback(
      (errorId: string) => {
        if (!editor) return;

        const { doc } = editor.state;
        let from: number | null = null;
        let to: number | null = null;

        doc.descendants((node, pos) => {
          if (from !== null) return false;
          node.marks.forEach((mark) => {
            if (
              mark.type.name === "reviewHighlight" &&
              mark.attrs.errorId === errorId
            ) {
              from = pos;
              to = pos + node.nodeSize;
            }
          });
          return true;
        });

        if (from !== null && to !== null) {
          editor
            .chain()
            .setTextSelection({ from, to })
            .unsetReviewHighlight()
            .setTextSelection(0)
            .run();
        }
      },
      [editor],
    );

    useImperativeHandle(
      ref,
      () => ({
        getText: () => editor?.getText() ?? "",
        getHTML: () => editor?.getHTML() ?? "",
        applyHighlights,
        clearHighlights,
        scrollToError,
        applySuggestion,
        removeHighlight,
      }),
      [
        editor,
        applyHighlights,
        clearHighlights,
        scrollToError,
        applySuggestion,
        removeHighlight,
      ],
    );

    return (
      <div className="bg-white rounded-lg border border-gray-200 shadow-sm overflow-auto h-full">
        <EditorContent editor={editor} className="h-full" />
      </div>
    );
  },
);

export default DocumentEditor;
