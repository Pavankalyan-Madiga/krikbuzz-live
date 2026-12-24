import { useEffect, useMemo, useRef, useState } from "react";

import {
  Activity,
  AlertCircle,
  CheckCircle2,
  MapPin,
  MessageCircle,
  Radio,
  RefreshCw,
  Send,
  ShieldCheck,
  Smile
} from "lucide-react";

import { useAuth } from "../../auth/context/AuthContext";

import matchesService from "../../matches/services/matchesService";
import scoreboardService from "../../matches/services/scoreboardService";
import AppLoader from "../../../components/AppLoader";

import useFanChat from "../hooks/useFanChat";

const QUICK_REACTIONS = ["🔥", "🏏", "👏", "😂", "💙", "😱"];

function formatTime(value) {
  if (!value) return "";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "";

  return date.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit"
  });
}

function getInitials(name) {
  return String(name || "Fan")
    .trim()
    .split(/\s+/)
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
}

function ChatMessage({ message, currentUserId }) {
  const isOwnMessage =
    String(message.user_id) === String(currentUserId);

  const isPending = message.status === "pending";

  return (
    <div className="flex items-start gap-3">
      <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-full bg-emerald-500/10 text-xs font-black text-emerald-500">
        {getInitials(message.username)}
      </div>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm font-bold text-primary">
            {message.username || "Cricket Fan"}
          </span>

          {isOwnMessage && (
            <span className="text-[9px] font-bold accent-text">
              YOU
            </span>
          )}

          <span className="text-[10px] text-subtle">
            {formatTime(message.created_at)}
          </span>
        </div>

        <div
          className={`mt-2 inline-block max-w-full rounded-2xl rounded-tl-sm px-4 py-3 ${
            isOwnMessage
              ? "accent-bg text-white"
              : "surface-soft text-primary"
          } ${isPending ? "opacity-70" : ""}`}
        >
          <p className="break-words text-sm leading-relaxed">
            {message.message}
          </p>
        </div>

        {isPending && (
          <p className="mt-1 flex items-center gap-1 text-[10px] text-amber-500">
            <RefreshCw size={10} className="animate-spin" />
            Checking message...
          </p>
        )}
      </div>
    </div>
  );
}

function MatchInfoPanel({ scoreboard, onlineCount }) {
  const innings = scoreboard?.innings || [];

  const currentInnings =
    innings.length > 0
      ? innings[innings.length - 1]
      : null;

  return (
    <div className="space-y-4">

      {/* Match scoreboard */}
      <section className="surface rounded-2xl px-4 py-3">
        <div className="mb-4 flex items-center gap-2">
          <Activity size={17} className="accent-text" />

          <h3 className="text-sm font-bold text-primary">
            Match scoreboard
          </h3>
        </div>

        {scoreboard ? (
          <>
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-xs font-bold text-muted">
                  {scoreboard.home_team_short_name || "HOME"}
                </p>

                <p className="mt-1 text-xs font-bold text-muted">
                  {scoreboard.away_team_short_name || "AWAY"}
                </p>
              </div>

              <div className="text-right">
                <p className="text-lg font-black text-primary">
                  {currentInnings
                    ? `${currentInnings.total_runs}/${currentInnings.wickets}`
                    : "—"}
                </p>

                <p className="mt-1 text-xs text-muted">
                  {currentInnings
                    ? `${currentInnings.overs} Overs`
                    : "Not started"}
                </p>
              </div>
            </div>

            <div className="mt-4 rounded-xl surface-soft p-3">
              <p className="text-[10px] font-bold uppercase tracking-wider text-muted">
                Current run rate
              </p>

              <p className="mt-1 text-xl font-black accent-text">
                {Number(
                  currentInnings?.run_rate || 0
                ).toFixed(2)}
              </p>
            </div>

            {scoreboard.venue && (
              <p className="mt-3 flex items-center gap-2 text-xs text-muted">
                <MapPin size={13} />
                {scoreboard.venue}
              </p>
            )}
          </>
        ) : (
          <p className="text-xs text-muted">
            Scoreboard information is unavailable.
          </p>
        )}
      </section>

      {/* AI moderation */}
      <section className="surface rounded-2xl p-4">
        <div className="flex items-center gap-2">
          <ShieldCheck size={18} className="text-emerald-500" />

          <h3 className="text-sm font-bold text-primary">
            AI moderation
          </h3>
        </div>

        <div className="mt-3 flex items-center gap-2 rounded-lg bg-emerald-500/10 p-2 text-xs font-semibold text-emerald-500">
          <CheckCircle2 size={14} />
          Moderation enabled
        </div>
      </section>
    </div>
  );
}

function FanChatPage() {
  const { user } = useAuth();

  const [matches, setMatches] = useState([]);
  const [selectedMatch, setSelectedMatch] = useState(null);

  const [scoreboard, setScoreboard] = useState(null);
  const [messageInput, setMessageInput] = useState("");
  const [onlineCount] = useState(0);

  const [loadingMatches, setLoadingMatches] = useState(true);
  const [loadingScoreboard, setLoadingScoreboard] = useState(false);

  const messagesContainerRef = useRef(null);
  const inputRef = useRef(null);

  const {
    messages,
    connectionStatus,
    loading,
    sending,
    error,
    moderationNotice,
    sendMessage,
    loadMessages
  } = useFanChat(selectedMatch?.id);

  const currentUserId = user?.id;

  // Load matches
  useEffect(() => {
    let active = true;

    async function loadMatches() {
      try {
        setLoadingMatches(true);

        const response = await matchesService.getAllMatches();

        const data = Array.isArray(response)
          ? response
          : response?.matches || [];

        if (!active) return;

        setMatches(data);

        const liveMatch = data.find(
          (match) =>
            String(match.status).toLowerCase() === "live"
        );

        setSelectedMatch(liveMatch || data[0] || null);
      } catch (err) {
        console.error("Unable to load matches:", err);
      } finally {
        if (active) {
          setLoadingMatches(false);
        }
      }
    }

    loadMatches();

    return () => {
      active = false;
    };
  }, []);

  // Load scoreboard
  useEffect(() => {
    let active = true;

    async function loadScoreboard() {
      if (!selectedMatch?.id) {
        setScoreboard(null);
        return;
      }

      try {
        setLoadingScoreboard(true);

        const data = await scoreboardService.getScoreboard(
          selectedMatch.id
        );

        if (active) {
          setScoreboard(data);
        }
      } catch (err) {
        console.error("Unable to load scoreboard:", err);

        if (active) {
          setScoreboard(null);
        }
      } finally {
        if (active) {
          setLoadingScoreboard(false);
        }
      }
    }

    loadScoreboard();

    return () => {
      active = false;
    };
  }, [selectedMatch?.id]);

  // Auto-scroll only the chat message panel, never the whole page.
  useEffect(() => {
    const container = messagesContainerRef.current;

    if (!container) return;

    container.scrollTo({
      top: container.scrollHeight,
      behavior: "smooth"
    });
  }, [messages]);

  // Display approved messages and own pending messages
  const displayMessages = useMemo(() => {
    return messages.filter((message) => {
      if (message.status === "visible") {
        return true;
      }

      return (
        message.status === "pending" &&
        String(message.user_id) === String(currentUserId)
      );
    });
  }, [messages, currentUserId]);

  // Send message
  async function handleSendMessage(event) {
    event.preventDefault();

    const message = messageInput.trim();

    if (!message || sending || !selectedMatch) {
      return;
    }

    // Clear input immediately
    setMessageInput("");

    const result = await sendMessage(message);

    // Restore text if the request failed
    if (result === false) {
      setMessageInput(message);
    }

    inputRef.current?.focus();
  }

  // Quick reactions
  function handleQuickReaction(emoji) {
    setMessageInput((previous) => previous + emoji);

    inputRef.current?.focus();
  }

  const statusConfig = {
    connected: {
      label: "LIVE CONNECTION",
      color: "bg-emerald-500"
    },
    connecting: {
      label: "CONNECTING",
      color: "bg-yellow-500"
    },
    error: {
      label: "CONNECTION ERROR",
      color: "bg-red-500"
    },
    disconnected: {
      label: "RECONNECTING",
      color: "bg-yellow-500"
    }
  };

  const connection =
    statusConfig[connectionStatus] ||
    statusConfig.disconnected;

  // Loading
  if (loadingMatches) {
    return (
      <AppLoader
        message="Loading Fan Chat..."
        fullScreen={false}
      />
    );
  }

  // No matches
  if (!selectedMatch) {
    return (
      <div className="surface rounded-2xl p-10 text-center">
        <MessageCircle
          size={36}
          className="mx-auto accent-text"
        />

        <h2 className="mt-4 text-xl font-bold text-primary">
          No matches available
        </h2>

        <p className="mt-2 text-sm text-muted">
          Fan chat will be available when a match is added.
        </p>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-[1600px] space-y-4">

      {/* Match selector */}
      <section className="surface rounded-2xl p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div>
              <h2 className="text-sm font-black text-primary">
                {selectedMatch.match_type || "Cricket Match"}
              </h2>

            </div>
          </div>

          <select
            value={selectedMatch.id}
            onChange={(event) => {
              const match = matches.find(
                (item) => item.id === event.target.value
              );

              if (match) {
                setSelectedMatch(match);
                setScoreboard(null);
                setMessageInput("");
              }
            }}
            className="max-w-full rounded-xl border border-app bg-[var(--surface-raised)] px-3 py-2 text-sm text-primary outline-none"
          >
            {matches.map((match) => (
              <option key={match.id} value={match.id}>
                {match.match_type} · {match.status}
              </option>
            ))}
          </select>
        </div>
      </section>

      {/* Three-column layout */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[250px_minmax(0,1fr)_280px]">

        {/* Left panel */}
        <aside className="space-y-4">

          <section className="surface rounded-2xl p-3">
            <div className="flex items-center gap-3 rounded-xl bg-[var(--accent-soft)] p-3 accent-text">
              <MessageCircle size={18} />
              <p className="text-sm font-semibold">Live Match Chat</p>
            </div>
          </section>

          <section className="surface rounded-2xl p-3">
            <h3 className="mb-3 text-sm font-semibold text-primary">
              Fan communities
            </h3>

            <div className="space-y-2">
              <div className="flex items-center gap-3 rounded-xl surface-soft p-3">
                <span className="text-xl">🇮🇳</span>

                <div>
                  <p className="text-sm font-bold text-primary">
                    India Fans
                  </p>

                </div>
              </div>

              <div className="flex items-center gap-3 rounded-xl surface-soft p-3">
                <span className="text-xl">🇦🇺</span>

                <div>
                  <p className="text-sm font-bold text-primary">
                    Australia Fans
                  </p>

                </div>
              </div>
            </div>
          </section>
        </aside>

        {/* Centre chat */}
        <section className="surface flex h-[650px] min-h-0 flex-col overflow-hidden rounded-2xl xl:h-[calc(100vh-220px)] xl:min-h-[520px] xl:max-h-[760px]">

          {/* Chat header */}
          <div className="flex items-center justify-between gap-3 border-b border-app px-4 py-3">
            <div className="flex items-center gap-3">
              <div>
                <h2 className="text-sm font-black text-primary">
                  Live conversation
                </h2>

              </div>
            </div>

            <button
              type="button"
              onClick={loadMessages}
              disabled={loading}
              className="rounded-lg p-2 text-muted transition hover:bg-[var(--surface-raised)]"
              title="Refresh messages"
            >
              <RefreshCw
                size={16}
                className={loading ? "animate-spin" : ""}
              />
            </button>
          </div>

          {/* Message list */}
          <div
            ref={messagesContainerRef}
            className="chat-messages-scroll min-h-0 flex-1 space-y-6 overflow-y-auto overscroll-contain p-4 sm:p-6"
          >

            {loading && displayMessages.length === 0 && (
              <div className="py-10 text-center text-sm text-muted">
                Loading messages...
              </div>
            )}

            {!loading && displayMessages.length === 0 && (
              <div className="py-16 text-center">
                <MessageCircle
                  size={34}
                  className="mx-auto text-muted"
                />

                <p className="mt-4 text-sm font-bold text-primary">
                  No messages yet
                </p>

                <p className="mt-2 text-xs text-muted">
                  Start the conversation with other cricket fans!
                </p>
              </div>
            )}

            {displayMessages.map((message) => (
              <ChatMessage
                key={message.id}
                message={message}
                currentUserId={currentUserId}
              />
            ))}

          </div>

          {/* Error */}
          {error && (
            <div className="mx-4 mb-2 flex items-center gap-2 rounded-xl bg-red-500/10 p-3 text-xs text-red-500">
              <AlertCircle size={15} />
              {error}
            </div>
          )}

          {/* Moderation notice */}
          {moderationNotice && (
            <div className="mx-4 mb-2 flex items-center gap-2 rounded-xl bg-emerald-500/10 p-3 text-xs text-emerald-500">
              <ShieldCheck size={15} />
              {moderationNotice}
            </div>
          )}

          {/* Composer */}
          <div className="border-t border-app p-4">

            <div className="mb-3 flex flex-wrap gap-2">
              {QUICK_REACTIONS.map((emoji) => (
                <button
                  key={emoji}
                  type="button"
                  onClick={() => handleQuickReaction(emoji)}
                  className="rounded-full border border-app px-3 py-2 text-lg transition hover:scale-110 hover:bg-[var(--surface-raised)]"
                >
                  {emoji}
                </button>
              ))}
            </div>

            <form
              onSubmit={handleSendMessage}
              className="flex items-center gap-2"
            >
              <div className="flex min-w-0 flex-1 items-center rounded-xl border border-app bg-[var(--surface-raised)] px-3">
                <Smile
                  size={19}
                  className="flex-shrink-0 text-muted"
                />

                <input
                  ref={inputRef}
                  value={messageInput}
                  onChange={(event) =>
                    setMessageInput(event.target.value)
                  }
                  placeholder="Type your message..."
                  maxLength={500}
                  className="min-w-0 flex-1 bg-transparent px-3 py-3 text-sm text-primary outline-none placeholder:text-muted"
                />

                <span className="text-[10px] text-muted">
                  {messageInput.length}/500
                </span>
              </div>

              <button
                type="submit"
                disabled={!messageInput.trim() || sending}
                className="flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-xl accent-bg text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
                aria-label="Send message"
              >
                {sending ? (
                  <RefreshCw
                    size={18}
                    className="animate-spin"
                  />
                ) : (
                  <Send size={18} />
                )}
              </button>
            </form>

          </div>
        </section>

        {/* Right panel */}
        <aside>
          {loadingScoreboard ? (
            <div className="surface rounded-2xl p-5 text-center">
              <RefreshCw
                size={20}
                className="mx-auto animate-spin accent-text"
              />

              <p className="mt-2 text-xs text-muted">
                Loading scoreboard...
              </p>
            </div>
          ) : (
            <MatchInfoPanel
              scoreboard={scoreboard}
              onlineCount={onlineCount}
            />
          )}
        </aside>
      </div>
    </div>
  );
}

export default FanChatPage;
