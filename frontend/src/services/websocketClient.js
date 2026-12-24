const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL;

export function createMatchWebSocket({
  matchId,
  token,
  lastEventId = 0,
  onOpen,
  onMessage,
  onError,
  onClose
}) {
  const parameters = new URLSearchParams({
    token,
    last_event_id: String(lastEventId)
  });

  const socket = new WebSocket(
    `${WS_BASE_URL}/ws/matches/${matchId}?${parameters.toString()}`
  );

  socket.onopen = () => {
    if (onOpen) {
      onOpen();
    }
  };

  socket.onmessage = (event) => {
    if (onMessage) {
      try {
        onMessage(JSON.parse(event.data));
      } catch (error) {
        console.error("Invalid WebSocket event:", error);
      }
    }
  };

  socket.onerror = (error) => {
    if (onError) {
      onError(error);
    }
  };

  socket.onclose = (event) => {
    if (onClose) {
      onClose(event);
    }
  };

  return socket;
}
