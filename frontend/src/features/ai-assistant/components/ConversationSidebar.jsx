import { MessageSquare, Plus, Trash2, Clock } from "lucide-react";

export default function ConversationSidebar({
  conversations,
  activeId,
  onSelect,
  onNewChat,
  loading,
}) {
  return (
    <aside className="flex h-full flex-col border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-950">
      <div className="flex items-center justify-between border-b border-slate-200 p-4 dark:border-slate-800">
        <h2 className="text-sm font-bold text-slate-800 dark:text-white">
          Conversations
        </h2>
        <button
          onClick={onNewChat}
          className="rounded-lg p-2 text-emerald-500 hover:bg-emerald-500/10"
          title="New conversation"
        >
          <Plus size={18} />
        </button>
      </div>

      <div className="flex-1 space-y-2 overflow-y-auto p-3">
        {loading ? (
          <p className="p-3 text-xs text-slate-400">Loading conversations...</p>
        ) : conversations.length === 0 ? (
          <p className="p-3 text-xs text-slate-400">
            Your conversations will appear here.
          </p>
        ) : (
          conversations.map((conversation) => (
            <button
              key={conversation.id}
              onClick={() => onSelect(conversation.id)}
              className={`w-full rounded-xl p-3 text-left transition ${
                String(activeId) === String(conversation.id)
                  ? "bg-emerald-500/10 text-emerald-600"
                  : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-900"
              }`}
            >
              <div className="flex items-start gap-2">
                <MessageSquare size={16} className="mt-0.5 shrink-0" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">
                    {conversation.title}
                  </p>
                  <p className="mt-1 flex items-center gap-1 text-[10px] text-slate-400">
                    <Clock size={10} />
                    {new Date(conversation.updated_at).toLocaleDateString()}
                  </p>
                </div>
              </div>
            </button>
          ))
        )}
      </div>

      <div className="border-t border-slate-200 p-3 text-center text-[10px] text-slate-400 dark:border-slate-800">
        Krikbuzz Live · AI Cricket Assistant
      </div>
    </aside>
  );
}
