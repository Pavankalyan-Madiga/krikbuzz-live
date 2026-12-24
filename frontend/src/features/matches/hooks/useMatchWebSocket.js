import { useCallback, useEffect, useRef, useState } from "react";
import { createMatchWebSocket } from "../../../services/websocketClient";

function useMatchWebSocket(
  matchId,
  onDelivery,
  onCommentary,
  onPredictionSettled
) {
  const [connectionStatus, setConnectionStatus] = useState("disconnected");

  const socketRef = useRef(null);
  const lastEventIdRef = useRef(0);
  const reconnectTimerRef = useRef(null);
  const reconnectAttemptsRef = useRef(0);

  const deliveryCallbackRef = useRef(onDelivery);
  const commentaryCallbackRef = useRef(onCommentary);
  const predictionCallbackRef = useRef(onPredictionSettled);

  useEffect(() => {
    deliveryCallbackRef.current = onDelivery;
    commentaryCallbackRef.current = onCommentary;
    predictionCallbackRef.current = onPredictionSettled;
  }, [onDelivery, onCommentary, onPredictionSettled]);

  const connect = useCallback(() => {
    const token = localStorage.getItem("access_token");

    if (!matchId || !token) {
      setConnectionStatus("disconnected");
      return;
    }

    setConnectionStatus("connecting");

    const socket = createMatchWebSocket({
      matchId,
      token,
      lastEventId: lastEventIdRef.current,

      onOpen: () => {
        reconnectAttemptsRef.current = 0;
        setConnectionStatus("connected");
      },

      onMessage: (event) => {
        const sequenceNumber = Number(event.sequence_number);

        if (
          !Number.isFinite(sequenceNumber) ||
          sequenceNumber <= lastEventIdRef.current
        ) {
          return;
        }

        lastEventIdRef.current = sequenceNumber;

        if (event.event_type === "delivery_recorded") {
          deliveryCallbackRef.current?.(event.payload);
        }

        if (event.event_type === "commentary_generated") {
          commentaryCallbackRef.current?.(event.payload);
        }

        if (event.event_type === "over_predictions_settled") {
          predictionCallbackRef.current?.(event.payload);
        }
      },

      onError: () => {
        setConnectionStatus("error");
      },

      onClose: () => {
        // Ignore intentional closes during cleanup.
        if (socketRef.current !== socket) {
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
          connect();
        }, delay);
      }
    });

    socketRef.current = socket;
  }, [matchId]);

  useEffect(() => {
    lastEventIdRef.current = 0;
    reconnectAttemptsRef.current = 0;

    connect();

    return () => {
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }

      if (socketRef.current) {
        const socket = socketRef.current;
        socketRef.current = null;
        socket.close();
      }
    };
  }, [connect]);

  return {
    connectionStatus,
    lastEventId: lastEventIdRef.current
  };
}

export default useMatchWebSocket;
