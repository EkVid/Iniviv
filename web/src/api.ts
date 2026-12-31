// Talks to the Flask server (brain/server.py)

export type Action = { name: string; args: Record<string, unknown> };

export type Stock = {
  name: string;
  symbol: string;
  currency: string;
  period: string;
  price: number;
  change: number;
  percent: number;
  since: string;
  updated: string;
  points: { label: string; price: number }[];
};

// what the server sends while Iniviv is answering
export type Event =
  | { type: "text"; text: string }
  | { type: "tool"; tool: string }
  | { type: "chart"; chart: Stock }
  | { type: "approval"; approval: Action[] }
  | { type: "error"; text: string };

export type Saved = {
  source: string;
  added: string;
  preview: string;
  passages: number;
};

async function request(method: string, path: string, body?: object): Promise<Response> {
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
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.error ?? "Something went wrong.");
  }
  return response;
}

async function call<T>(method: string, path: string, body?: object): Promise<T> {
  return (await request(method, path, body)).json();
}

// Reads the answer line by line as it arrives, instead of waiting for all of it.
async function* live(path: string, body: object): AsyncGenerator<Event> {
  const response = await request("POST", path, body);
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader();
  let rest = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) return;
    const lines = (rest + value).split("\n");
    rest = lines.pop()!; // the last line may not be complete yet
    for (const line of lines) yield JSON.parse(line);
  }
}

export const sendMessage = (chatId: string, text: string) =>
  live("/api/chat", { chat_id: chatId, text });

export const sendApproval = (chatId: string, allow: boolean) =>
  live("/api/approve", { chat_id: chatId, allow });

export const listMemory = () => call<Saved[]>("GET", "/api/memory");

export const addLink = (url: string) => call("POST", "/api/memory/link", { url });

export function addFile(file: File) {
  const form = new FormData();
  form.append("file", file);
  return call("POST", "/api/memory/file", form);
}

export const removeSaved = (source: string) => call("DELETE", "/api/memory", { source });
