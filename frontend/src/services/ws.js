import { WS_URL } from "./api";

export function openLiveSocket(onMessage) {
  const ws = new WebSocket(`${WS_URL}/ws/live`);
  ws.onmessage = (e) => {
    try {
      onMessage(JSON.parse(e.data));
    } catch {
      /* ignore */
    }
  };
  ws.onclose = () => setTimeout(() => openLiveSocket(onMessage), 3000);
  // periodic ping so the server's receive loop doesn't hang
  const ping = setInterval(() => {
    if (ws.readyState === 1) ws.send("ping");
  }, 25000);
  ws.addEventListener("close", () => clearInterval(ping));
  return ws;
}
