import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Bot, User, Copy, Check } from "lucide-react";
import { useState } from "react";

export default function ChatMessage({ message }) {
  const isAssistant = message.role === "assistant";
  const [copied, setCopied] = useState(false);

  const copyMessage = async () => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard unavailable.
    }
  };

  return (
    <div className={`flex gap-3 ${isAssistant ? "" : "flex-row-reverse"}`}>
      <div
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
          isAssistant
            ? "bg-emerald-500/15 text-emerald-500"
            : "bg-blue-500/15 text-blue-500"
        }`}
      >
        {isAssistant ? <Bot size={19} /> : <User size={19} />}
      </div>

      <div className={`min-w-0 max-w-[90%] ${isAssistant ? "" : "text-right"}`}>
        <p className="mb-2 text-xs font-medium text-slate-400">
          {isAssistant ? "Krikbuzz AI" : "You"}
        </p>

        <div
          className={`rounded-2xl px-4 py-3 text-sm leading-7 ${
            isAssistant
              ? "rounded-tl-sm bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-200"
              : "rounded-tr-sm bg-emerald-500 text-white"
          }`}
        >
          {isAssistant ? (
            <div className="ai-markdown">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  h1: ({ children }) => (
                    <h1 className="mb-3 mt-4 text-xl font-bold">{children}</h1>
                  ),
                  h2: ({ children }) => (
                    <h2 className="mb-2 mt-4 text-lg font-bold">{children}</h2>
                  ),
                  h3: ({ children }) => (
                    <h3 className="mb-2 mt-3 text-base font-semibold">{children}</h3>
                  ),
                  p: ({ children }) => (
                    <p className="mb-3 last:mb-0">{children}</p>
                  ),
                  strong: ({ children }) => (
                    <strong className="font-bold text-slate-950 dark:text-white">
                      {children}
                    </strong>
                  ),
                  ul: ({ children }) => (
                    <ul className="mb-3 ml-5 list-disc space-y-1">{children}</ul>
                  ),
                  ol: ({ children }) => (
                    <ol className="mb-3 ml-5 list-decimal space-y-1">{children}</ol>
                  ),
                  li: ({ children }) => <li>{children}</li>,
                  table: ({ children }) => (
                    <div className="my-4 max-w-full overflow-x-auto rounded-xl border border-slate-300 dark:border-slate-600">
                      <table className="w-full min-w-[380px] border-collapse text-left text-xs">
                        {children}
                      </table>
                    </div>
                  ),
                  thead: ({ children }) => (
                    <thead className="bg-slate-200 dark:bg-slate-700">
                      {children}
                    </thead>
                  ),
                  th: ({ children }) => (
                    <th className="border-b border-slate-300 px-3 py-2 font-semibold dark:border-slate-600">
                      {children}
                    </th>
                  ),
                  td: ({ children }) => (
                    <td className="border-b border-slate-200 px-3 py-2 dark:border-slate-700">
                      {children}
                    </td>
                  ),
                  blockquote: ({ children }) => (
                    <blockquote className="my-3 border-l-4 border-emerald-500 pl-3 text-slate-500">
                      {children}
                    </blockquote>
                  ),
                  code: ({ children }) => (
                    <code className="rounded bg-slate-200 px-1.5 py-0.5 text-xs dark:bg-slate-700">
                      {children}
                    </code>
                  ),
                  hr: () => (
                    <hr className="my-4 border-slate-300 dark:border-slate-600" />
                  ),
                }}
              >
                {message.content}
              </ReactMarkdown>
            </div>
          ) : (
            <p className="whitespace-pre-wrap break-words">
              {message.content}
            </p>
          )}
        </div>

        {isAssistant && (
          <button
            onClick={copyMessage}
            className="mt-2 inline-flex items-center gap-1 text-xs text-slate-400 transition hover:text-emerald-500"
          >
            {copied ? <Check size={13} /> : <Copy size={13} />}
            {copied ? "Copied" : "Copy"}
          </button>
        )}
      </div>
    </div>
  );
}
