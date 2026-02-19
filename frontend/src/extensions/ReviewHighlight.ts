/** Custom TipTap Mark for review error highlights. */

import { Mark, mergeAttributes } from "@tiptap/core";

export interface ReviewHighlightOptions {
  HTMLAttributes: Record<string, string>;
}

declare module "@tiptap/core" {
  interface Commands<ReturnType> {
    reviewHighlight: {
      setReviewHighlight: (attrs: {
        errorId: string;
        category: string;
      }) => ReturnType;
      unsetReviewHighlight: () => ReturnType;
      removeAllReviewHighlights: () => ReturnType;
    };
  }
}

export const ReviewHighlight = Mark.create<ReviewHighlightOptions>({
  name: "reviewHighlight",

  addOptions() {
    return { HTMLAttributes: {} };
  },

  addAttributes() {
    return {
      errorId: {
        default: null,
        parseHTML: (el) => el.getAttribute("data-error-id"),
        renderHTML: (attrs) => {
          if (!attrs.errorId) return {};
          return { "data-error-id": attrs.errorId as string };
        },
      },
      category: {
        default: null,
        parseHTML: (el) => el.getAttribute("data-category"),
        renderHTML: (attrs) => {
          if (!attrs.category) return {};
          return { "data-category": attrs.category as string };
        },
      },
    };
  },

  parseHTML() {
    return [{ tag: "span.review-highlight" }];
  },

  renderHTML({ HTMLAttributes }) {
    return [
      "span",
      mergeAttributes(this.options.HTMLAttributes, HTMLAttributes, {
        class: "review-highlight",
      }),
      0,
    ];
  },

  addCommands() {
    return {
      setReviewHighlight:
        (attributes) =>
        ({ commands }) =>
          commands.setMark(this.name, attributes),

      unsetReviewHighlight:
        () =>
        ({ commands }) =>
          commands.unsetMark(this.name),

      removeAllReviewHighlights:
        () =>
        ({ tr, dispatch }) => {
          if (dispatch) {
            const { doc } = tr;
            const markType = this.type;
            doc.descendants((node, pos) => {
              node.marks.forEach((mark) => {
                if (mark.type === markType) {
                  tr.removeMark(pos, pos + node.nodeSize, markType);
                }
              });
            });
          }
          return true;
        },
    };
  },
});
