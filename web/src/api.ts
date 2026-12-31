// Talks to the Flask server (brain/server.py)

export type Action = { name: string; args: Record<string, unknown> };

export type Answer =
  | { type: "reply"; text: string }
  | { type: "approval"; actions: Action[] };

export type Saved = {
  source: string;
  added: string;
  preview: string;
  passages: number;
};

async function call<T>(method: string, path: string, body?: object): Promise<T> {
  const isForm = body instanceof FormData;
  let response: Response;
  try {
    response = await fetch(path, {
      method,
      headers: {
        "X-Iniviv": "1", // proves the request came from this page
        ...(body && !isForm ? { "Content-Type": "application/json" } : {}),
      },
      body: isForm ? body : body && JSON.stringify(body),
    });
  } catch {
    throw new Error("Can't reach Iniviv. Is python -m brain.server running?");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error ?? "Something went wrong.");
  return data;
}

export const sendMessage = (chatId: string, text: string) =>
  call<Answer>("POST", "/api/chat", { chat_id: chatId, text });

export const sendApproval = (chatId: string, allow: boolean) =>
  call<Answer>("POST", "/api/approve", { chat_id: chatId, allow });

export const listMemory = () => call<Saved[]>("GET", "/api/memory");

export const addLink = (url: string) => call("POST", "/api/memory/link", { url });

export function addFile(file: File) {
  const form = new FormData();
  form.append("file", file);
  return call("POST", "/api/memory/file", form);
}

export const removeSaved = (source: string) => call("DELETE", "/api/memory", { source });
