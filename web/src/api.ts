// Talks to the Flask server (brain/server.py)

export type Action = { name: string; args: Record<string, unknown> };

export type Answer =
  | { type: "reply"; text: string }
  | { type: "approval"; actions: Action[] };

async function post(path: string, body: object): Promise<Answer> {
  let response: Response;
  try {
    response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach Iniviv. Is python -m brain.server running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error ?? "Something went wrong.");
  return data;
}

export const sendMessage = (chatId: string, text: string) =>
  post("/api/chat", { chat_id: chatId, text });

export const sendApproval = (chatId: string, allow: boolean) =>
  post("/api/approve", { chat_id: chatId, allow });
