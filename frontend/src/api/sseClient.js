import { API_BASE_URL, getStoredTokens } from "./client";

/**
 * Consume FastAPI SSE token stream for real-time AI coaching responses.
 */
export async function streamCoachingPrompt({
  sessionId,
  message,
  topicCategory,
  onSources,
  onReset,
  onToken,
  onDone,
  onError,
  signal,
}) {
  const tokens = getStoredTokens();
  const response = await fetch(`${API_BASE_URL}/chat/sessions/${sessionId}/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(tokens?.access_token ? { Authorization: `Bearer ${tokens.access_token}` } : {}),
    },
    body: JSON.stringify({
      message,
      ...(topicCategory ? { topic_category: topicCategory } : {}),
    }),
    signal,
  });

  if (!response.ok) {
    let errorMsg = `Request failed with status ${response.status}`;
    try {
      const data = await response.json();
      errorMsg = data?.error?.message || errorMsg;
    } catch {
      // Ignore JSON parse failures on non-JSON errors
    }
    throw new Error(errorMsg);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const events = buffer.split("\n\n");
    buffer = events.pop() || "";

    for (const rawEvent of events) {
      const lines = rawEvent.split("\n");
      let eventName = "message";
      const dataLines = [];

      for (const line of lines) {
        if (line.startsWith("event:")) {
          eventName = line.slice(6).trim();
        } else if (line.startsWith("data:")) {
          dataLines.push(line.slice(5).trim());
        }
      }

      if (!dataLines.length) continue;
      const payload = JSON.parse(dataLines.join("\n"));

      if (eventName === "sources") {
        onSources?.(payload.sources || []);
      } else if (eventName === "reset") {
        onReset?.();
      } else if (eventName === "token") {
        onToken?.(payload.token || "");
      } else if (eventName === "done") {
        onDone?.(payload);
      } else if (eventName === "error") {
        onError?.(payload);
      }
    }
  }
}
