import { useState } from "react";
import { Send, LoaderCircle } from "lucide-react";

export default function MessageInput({ onSend, sending, disabled }) {
  const [content, setContent] = useState("");

  const handleSubmit = (event) => {
    event.preventDefault();

    const value = content.trim();

    if (!value || sending || disabled) return;

    onSend(value);
    setContent("");
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="border-t border-slate-200 p-4 dark:border-slate-800"
    >
      <div className="flex items-end gap-3 rounded-2xl border border-slate-200 bg-white p-2 dark:border-slate-700 dark:bg-slate-900">
        <textarea
          value={content}
          onChange={(event) => setContent(event.target.value.slice(0, 2000))}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              handleSubmit(event);
            }
          }}
          placeholder="Ask anything about cricket..."
          rows={2}
          maxLength={2000}
          disabled={disabled || sending}
          className="max-h-32 min-h-12 flex-1 resize-none bg-transparent px-3 py-2 text-sm text-slate-800 outline-none placeholder:text-slate-400 dark:text-white"
        />

        <button
          type="submit"
          disabled={!content.trim() || sending || disabled}
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-500 text-white transition hover:bg-emerald-600 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {sending ? (
            <LoaderCircle size={19} className="animate-spin" />
          ) : (
            <Send size={18} />
          )}
        </button>
      </div>

      <div className="mt-2 flex justify-between px-1 text-[11px] text-slate-400">
        <span>Enter to send · Shift + Enter for new line</span>
        <span>{content.length}/2000</span>
      </div>
    </form>
  );
}
