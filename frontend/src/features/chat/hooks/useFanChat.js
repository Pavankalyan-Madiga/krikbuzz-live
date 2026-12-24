import {
  useCallback,
  useEffect,
  useRef,
  useState
} from "react";

import chatService from "../services/chatService";

const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL;

function normalizeMessage(message) {
  return {
    id: String(message.id || message.chat_message_id || ""),
    user_id: String(message.user_id || ""),
    username: message.username || "Cricket Fan",
    message: message.message || "",
    status: message.status || "visible",
    moderation_status: message.moderation_status || "approved",
    moderation_reason: message.moderation_reason || null,
    created_at: message.created_at || new Date().toISOString()
  };
}

function useFanChat(matchId) {
  const [messages, setMessages] = useState([]);
  const [connectionStatus, setConnectionStatus] = useState("disconnected");
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [moderationNotice, setModerationNotice] = useState("");

  const socketRef = useRef(null);
  const lastEventIdRef = useRef(0);
  const reconnectTimerRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);

  const activeMatchIdRef = useRef(matchId);

  // Maps server message IDs to moderation events received early.
  const moderationResultsRef = useRef(new Map());

  // Maps temporary frontend IDs to server IDs.
  const temporaryMessagesRef = useRef(new Map());

  const pendingMessageIdsRef = useRef(new Set());

  const addOrUpdateMessage = useCallback((rawMessage) => {
    const message = normalizeMessage(rawMessage);

    if (!message.id) return;

    setMessages((previous) => {
      const index = previous.findIndex(
        (item) => item.id === message.id
      );

      if (index === -1) {
        return [...previous, message].slice(-200);
      }

      const updated = [...previous];

      updated[index] = {
        ...updated[index],
        ...message
      };

      return updated;
    });
  }, []);

  const loadMessages = useCallback(async () => {
    if (!matchId) return;

    const requestedMatchId = matchId;

    try {
      setLoading(true);
      setError("");

      const response = await chatService.getMessages(
        requestedMatchId
      );

      if (activeMatchIdRef.current !== requestedMatchId) {
        return;
      }

      const history = Array.isArray(response)
        ? response
        : response.messages || [];

      const visibleMessages = history
        .filter((item) => item.status === "visible")
        .map(normalizeMessage)
        .filter((item) => item.id);

      setMessages((previous) => {
        const merged = new Map();

        visibleMessages.forEach((item) => {
          merged.set(item.id, item);
        });

        previous
          .filter((item) => item.status === "pending")
          .forEach((item) => {
            if (!merged.has(item.id)) {
              merged.set(item.id, item);
            }
          });

        return Array.from(merged.values()).slice(-200);
      });

    } catch (err) {
      if (activeMatchIdRef.current !== requestedMatchId) {
        return;
      }

      console.error("Chat history loading failed:", err);

      setError(
        err.response?.data?.detail ||
        "Unable to load chat history."
      );

    } finally {
      if (activeMatchIdRef.current === requestedMatchId) {
        setLoading(false);
      }
    }
  }, [matchId]);

  const sendMessage = useCallback(async (message) => {
    const trimmedMessage = message.trim();

    if (!matchId || !trimmedMessage || sending) {
      return false;
    }

    const requestedMatchId = matchId;
    const temporaryId = `temp-${crypto.randomUUID()}`;

    const currentUserId =
      localStorage.getItem("user_id") || "";

    const username =
      localStorage.getItem("full_name") || "You";

    const optimisticMessage = {
      id: temporaryId,
      user_id: currentUserId,
      username,
      message: trimmedMessage,
      status: "pending",
      moderation_status: "pending",
      moderation_reason: null,
      created_at: new Date().toISOString()
    };

    // Show the message immediately, before the API responds.
    temporaryMessagesRef.current.set(
      temporaryId,
      {
        message: trimmedMessage,
        user_id: currentUserId
      }
    );

    pendingMessageIdsRef.current.add(temporaryId);

    addOrUpdateMessage(optimisticMessage);

    setError("");
    setModerationNotice("Message submitted. AI is checking it.");

    try {
      setSending(true);

      const response = await chatService.sendMessage(
        requestedMatchId,
        trimmedMessage
      );

      if (activeMatchIdRef.current !== requestedMatchId) {
        return false;
      }

      const chatMessage = response?.chat_message;

      if (!chatMessage) {
        throw new Error("Server did not return the submitted message.");
      }

      const serverId = String(chatMessage.id);

      const moderationResult =
        moderationResultsRef.current.get(serverId);

      temporaryMessagesRef.current.delete(temporaryId);
      pendingMessageIdsRef.current.delete(temporaryId);

      // Remove temporary message and reconcile with server response.
      setMessages((previous) => {
        const withoutTemporary = previous.filter(
          (item) => item.id !== temporaryId
        );

        const existingIndex = withoutTemporary.findIndex(
          (item) => item.id === serverId
        );

        let finalMessage = normalizeMessage(chatMessage);

        if (moderationResult?.status === "approved") {
          finalMessage = {
            ...finalMessage,
            status: "visible",
            moderation_status: "approved"
          };
        } else if (moderationResult?.status === "rejected") {
          return withoutTemporary.filter(
            (item) => item.id !== serverId
          );
        } else {
          finalMessage = {
            ...finalMessage,
            status: "pending",
            moderation_status: "pending"
          };

          pendingMessageIdsRef.current.add(serverId);
        }

        if (existingIndex !== -1) {
          withoutTemporary[existingIndex] = {
            ...withoutTemporary[existingIndex],
            ...finalMessage
          };

          return withoutTemporary;
        }

        return [...withoutTemporary, finalMessage].slice(-200);
      });

      if (moderationResult?.status === "rejected") {
        setModerationNotice(
          moderationResult.reason ||
          "Your message was rejected by moderation."
        );
      } else if (moderationResult?.status === "approved") {
        pendingMessageIdsRef.current.delete(serverId);
        setModerationNotice("");
      }

      moderationResultsRef.current.delete(serverId);

      return response;

    } catch (err) {
      console.error("Message sending error:", err);

      temporaryMessagesRef.current.delete(temporaryId);
      pendingMessageIdsRef.current.delete(temporaryId);

      setMessages((previous) =>
        previous.filter((item) => item.id !== temporaryId)
      );

      setError(
        err.response?.data?.detail ||
        err.message ||
        "Unable to send your message."
      );

      setModerationNotice("");

      return false;

    } finally {
      setSending(false);
    }
  }, [matchId, sending, addOrUpdateMessage]);

  // Reset state when changing matches.
  useEffect(() => {
    activeMatchIdRef.current = matchId;

    lastEventIdRef.current = 0;
    reconnectAttemptsRef.current = 0;

    moderationResultsRef.current.clear();
    temporaryMessagesRef.current.clear();
    pendingMessageIdsRef.current.clear();

    setMessages([]);
    setError("");
    setModerationNotice("");

    if (matchId) {
      loadMessages();
    }

  }, [matchId, loadMessages]);

  // WebSocket connection.
  useEffect(() => {
    if (!matchId) {
      setConnectionStatus("disconnected");
      return;
    }

    let disposed = false;

    function connect() {
      const token = localStorage.getItem("access_token");

      if (!token || disposed) {
        setConnectionStatus("disconnected");
        return;
      }

      setConnectionStatus("connecting");

      const parameters = new URLSearchParams({
        token,
        last_event_id: String(lastEventIdRef.current)
      });

      const socket = new WebSocket(
        `${WS_BASE_URL}/ws/matches/${matchId}?${parameters.toString()}`
      );

      socketRef.current = socket;

      socket.onopen = () => {
        if (disposed) return;

        reconnectAttemptsRef.current = 0;
        setConnectionStatus("connected");
      };

      socket.onmessage = (event) => {
        if (disposed) return;

        try {
          const data = JSON.parse(event.data);

          const sequenceNumber = Number(data.sequence_number);

          if (
            Number.isFinite(sequenceNumber) &&
            sequenceNumber > 0
          ) {
            if (sequenceNumber <= lastEventIdRef.current) {
              return;
            }

            lastEventIdRef.current = sequenceNumber;
          }

          const payload = data.payload || {};

          if (data.event_type === "chat_message") {
            const serverId = String(
              payload.chat_message_id || ""
            );

            if (!serverId) return;

            moderationResultsRef.current.set(serverId, {
              status: "approved"
            });

            // Find this user's optimistic message and replace it.
            setMessages((previous) => {
              const temporaryIndex = previous.findIndex(
                (item) =>
                  item.status === "pending" &&
                  item.user_id === String(payload.user_id) &&
                  item.message === payload.message &&
                  item.id.startsWith("temp-")
              );

              const approvedMessage = normalizeMessage({
                id: serverId,
                user_id: payload.user_id,
                username: payload.username,
                message: payload.message,
                status: "visible",
                moderation_status: "approved",
                created_at: data.created_at
              });

              if (temporaryIndex !== -1) {
                const updated = [...previous];
                const temporaryId = updated[temporaryIndex].id;

                temporaryMessagesRef.current.delete(temporaryId);
                pendingMessageIdsRef.current.delete(temporaryId);

                updated[temporaryIndex] = approvedMessage;

                return updated;
              }

              const existingIndex = previous.findIndex(
                (item) => item.id === serverId
              );

              if (existingIndex !== -1) {
                const updated = [...previous];
                updated[existingIndex] = approvedMessage;
                return updated;
              }

              return [...previous, approvedMessage].slice(-200);
            });

            pendingMessageIdsRef.current.delete(serverId);
            setModerationNotice("");
          }

          if (data.event_type === "chat_moderation_result") {
            const serverId = String(
              payload.chat_message_id || ""
            );

            if (!serverId) return;

            const reason =
              payload.reason ||
              "Your message was rejected by moderation.";

            moderationResultsRef.current.set(serverId, {
              status: "rejected",
              reason
            });

            const wasMyMessage = pendingMessageIdsRef.current.has(
              serverId
            );

            pendingMessageIdsRef.current.delete(serverId);

            setMessages((previous) => {
              const matchingTemporary = previous.find(
                (item) =>
                  item.status === "pending" &&
                  item.user_id === String(payload.user_id) &&
                  item.id.startsWith("temp-")
              );

              if (matchingTemporary) {
                temporaryMessagesRef.current.delete(
                  matchingTemporary.id
                );

                pendingMessageIdsRef.current.delete(
                  matchingTemporary.id
                );
              }

              return previous.filter(
                (item) =>
                  item.id !== serverId &&
                  item.id !== matchingTemporary?.id
              );
            });

            if (wasMyMessage) {
              setModerationNotice(reason);
            }
          }

        } catch (err) {
          console.error("Invalid WebSocket event:", err);
        }
      };

      socket.onerror = () => {
        if (!disposed) {
          setConnectionStatus("error");
        }
      };

      socket.onclose = () => {
        if (
          disposed ||
          socketRef.current !== socket
        ) {
          return;
        }

        socketRef.current = null;

        setConnectionStatus("disconnected");

        const delay = Math.min(
          1000 * 2 ** reconnectAttemptsRef.current,
          15000
        );

        reconnectAttemptsRef.current += 1;

        reconnectTimerRef.current = setTimeout(() => {
          if (!disposed) connect();
        }, delay);
      };
    }

    connect();

    return () => {
      disposed = true;

      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
        reconnectTimerRef.current = null;
      }

      if (socketRef.current) {
        const socket = socketRef.current;
        socketRef.current = null;
        socket.close();
      }
    };

  }, [matchId]);

  return {
    messages,
    connectionStatus,
    loading,
    sending,
    error,
    moderationNotice,
    sendMessage,
    loadMessages
  };
}

export default useFanChat;
