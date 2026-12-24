
import { useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, LoaderCircle, Menu, X } from "lucide-react";

import aiAssistantService from "../services/aiAssistantService";
import matchesService from "../../matches/services/matchesService";

import AIChatHeader from "../components/AIChatHeader";
import ChatMessage from "../components/ChatMessage";
import MessageInput from "../components/MessageInput";
import SuggestedQuestions from "../components/SuggestedQuestions";
import MatchContextCard from "../components/MatchContextCard";
import ConversationSidebar from "../components/ConversationSidebar";

export default function MatchAIPage() {
  const [conversations, setConversations] = useState([]);
  const [activeConversation, setActiveConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [matches, setMatches] = useState([]);
  const [selectedMatchId, setSelectedMatchId] = useState("");

  const [loadingConversations, setLoadingConversations] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [sending, setSending] = useState(false);

  const [error, setError] = useState("");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const messagesEndRef = useRef(null);
  const activeConversationRef = useRef(null);

  const selectedMatch = matches.find(
    (match) => String(match.id) === String(selectedMatchId)
  );

  const loadConversations = useCallback(async () => {
    try {
      setLoadingConversations(true);
      setError("");

      const data = await aiAssistantService.getConversations();
      setConversations(data);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load conversations."
      );
    } finally {
      setLoadingConversations(false);
    }
  }, []);

  const loadMatches = useCallback(async () => {
    try {
      const data = await matchesService.getAllMatches();
      setMatches(Array.isArray(data) ? data : []);
    } catch (err) {
      console.error("Failed to load matches:", err);
    }
  }, []);

  useEffect(() => {
    loadConversations();
    loadMatches();
  }, [loadConversations, loadMatches]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end"
    });
  }, [messages, sending]);

  const openConversation = async (conversationId) => {
    activeConversationRef.current = conversationId;

    setActiveConversation(conversationId);
    setError("");
    setLoadingMessages(true);
    setSidebarOpen(false);
    setMessages([]);

    try {
      const data = await aiAssistantService.getConversation(
        conversationId
      );

      if (
        String(activeConversationRef.current) !==
        String(conversationId)
      ) {
        return;
      }

      setMessages(data.messages || []);
      setSelectedMatchId(data.match_id || "");
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to load this conversation."
      );
    } finally {
      if (
        String(activeConversationRef.current) ===
        String(conversationId)
      ) {
        setLoadingMessages(false);
      }
    }
  };

  const createNewConversation = async () => {
    setError("");
    setMessages([]);
    setLoadingMessages(false);

    try {
      const conversation = await aiAssistantService.createConversation(
        selectedMatchId || null,
        selectedMatch
          ? `${selectedMatch.home_team_name} vs ${selectedMatch.away_team_name}`
          : "New Match Conversation"
      );

      activeConversationRef.current = conversation.id;

      setConversations((previous) => [
        conversation,
        ...previous
      ]);

      setActiveConversation(conversation.id);
      setMessages([]);
      setSidebarOpen(false);
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to create conversation."
      );
    }
  };

  const sendMessage = async (content) => {
    if (sending || !content.trim()) {
      return;
    }

    let conversationId = activeConversation;

    try {
      setError("");
      setSending(true);

      if (!conversationId) {
        const conversation = await aiAssistantService.createConversation(
          selectedMatchId || null,
          selectedMatch
            ? `${selectedMatch.home_team_name} vs ${selectedMatch.away_team_name}`
            : "New Match Conversation"
        );

        conversationId = conversation.id;

        activeConversationRef.current = conversationId;

        setActiveConversation(conversationId);

        setConversations((previous) => [
          conversation,
          ...previous
        ]);
      }

      const userMessage = {
        id: `temp-${Date.now()}`,
        role: "user",
        content
      };

      setMessages((previous) => [
        ...previous,
        userMessage
      ]);

      const response = await aiAssistantService.sendMessage(
        conversationId,
        content
      );

      if (
        String(activeConversationRef.current) ===
        String(conversationId)
      ) {
        setMessages((previous) => [
          ...previous.filter(
            (message) =>
              !String(message.id).startsWith("temp-")
          ),
          userMessage,
          response
        ]);
      }

      setConversations((previous) =>
        previous.map((item) =>
          String(item.id) === String(conversationId)
            ? {
                ...item,
                updated_at: new Date().toISOString()
              }
            : item
        )
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Unable to get an AI response. Please try again."
      );
    } finally {
      setSending(false);
    }
  };

  const handleMatchChange = (matchId) => {
    activeConversationRef.current = null;

    setSelectedMatchId(matchId);
    setActiveConversation(null);
    setMessages([]);
    setError("");
  };

  const handleSuggestedQuestion = (question) => {
    sendMessage(question);
  };

  return (
    <div className="relative flex h-[calc(100vh-64px)] min-h-[560px] overflow-hidden rounded-xl border border-app bg-app">

      {sidebarOpen && (
        <button
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close conversations"
        />
      )}

      <aside
        className={`
          absolute inset-y-0 left-0 z-40 w-56
          border-r border-app bg-app
          transition-transform duration-200
          lg:static lg:translate-x-0
          ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}
        `}
      >
        <ConversationSidebar
          conversations={conversations}
          activeId={activeConversation}
          onSelect={openConversation}
          onNewChat={createNewConversation}
          loading={loadingConversations}
        />
      </aside>

      <main className="flex min-w-0 flex-1 flex-col">

        <div className="flex h-12 items-center gap-2 border-b border-app px-3 lg:hidden">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="rounded-lg p-2 text-secondary hover:bg-hover"
            aria-label="Toggle conversations"
          >
            {sidebarOpen ? <X size={18} /> : <Menu size={18} />}
          </button>

          <span className="text-sm font-semibold text-primary">
            Match AI
          </span>
        </div>

        <AIChatHeader
          onNewChat={createNewConversation}
          selectedMatch={selectedMatch}
        />

        <div className="scrollbar-hide min-h-0 flex-1 overflow-y-auto px-4 py-4 sm:px-6">

          <div className="mx-auto flex min-h-full w-full max-w-5xl flex-col">

            <MatchContextCard
              matches={matches}
              selectedMatchId={selectedMatchId}
              onChange={handleMatchChange}
            />

            {error && (
              <div className="mt-4 flex items-center gap-2 rounded-lg border border-red-500/20 bg-red-500/10 p-3 text-sm text-red-400">
                <AlertCircle size={16} />
                <span>{error}</span>
              </div>
            )}

            {loadingMessages ? (
              <div className="flex flex-1 items-center justify-center">
                <LoaderCircle
                  size={28}
                  className="animate-spin text-emerald-500"
                />
              </div>
            ) : messages.length === 0 ? (
              <div className="flex flex-1 flex-col items-center justify-center py-10">

                <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl border border-emerald-500/20 bg-emerald-500/10 text-emerald-500">
                  <span className="text-2xl">✦</span>
                </div>

                <h2 className="text-lg font-semibold text-primary">
                  Ask Krikbuzz AI
                </h2>

                <div className="mt-6 w-full max-w-2xl">
                  <SuggestedQuestions
                    onSelect={handleSuggestedQuestion}
                    disabled={sending}
                  />
                </div>

              </div>
            ) : (
              <div className="flex-1 space-y-5 py-5">

                {messages.map((message) => (
                  <ChatMessage
                    key={message.id}
                    message={message}
                  />
                ))}

                {sending && (
                  <div className="flex items-center gap-3 py-3 text-sm text-secondary">
                    <LoaderCircle
                      size={18}
                      className="animate-spin text-emerald-500"
                    />
                    Krikbuzz AI is thinking...
                  </div>
                )}

                <div ref={messagesEndRef} />

              </div>
            )}

          </div>
        </div>

        <div className="w-full border-t border-app px-4 py-3 sm:px-6">
          <div className="mx-auto max-w-5xl">
            <MessageInput
              onSend={sendMessage}
              sending={sending}
              disabled={loadingMessages}
            />
          </div>
        </div>

      </main>
    </div>
  );
}
