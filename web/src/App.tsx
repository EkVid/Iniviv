import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { sendApproval, sendMessage, type Action, type Answer } from "./api";
import Approval from "./Approval";

type Message = { from: "you" | "iniviv" | "note" | "error"; text: string };

const IDEAS = ["Open Gmail", "Play lo-fi on YouTube", "What do my notes say about "];

export default function App() {
  const [chatId, setChatId] = useState(() => crypto.randomUUID());
  const [messages, setMessages] = useState<Message[]>([]);
  const [pending, setPending] = useState<Action[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, pending, busy]);

  useEffect(() => {
    if (!busy && !pending) input.current?.focus();
  }, [busy, pending]);

  const add = (message: Message) => setMessages((all) => [...all, message]);

  async function handle(request: Promise<Answer>) {
    setBusy(true);
    try {
      const answer = await request;
      if (answer.type === "approval") setPending(answer.actions);
      else add({ from: "iniviv", text: answer.text });
    } catch (error) {
      add({ from: "error", text: (error as Error).message });
    } finally {
      setBusy(false);
    }
  }

  function send(text: string) {
    if (!text.trim() || busy || pending) return;
    add({ from: "you", text: text.trim() });
    setDraft("");
    handle(sendMessage(chatId, text));
  }

  function answer(allow: boolean) {
    setPending(null);
    add({ from: "note", text: allow ? "You allowed it" : "You denied it" });
    handle(sendApproval(chatId, allow));
  }

  function newChat() {
    setChatId(crypto.randomUUID());
    setMessages([]);
    setPending(null);
  }

  function useIdea(idea: string) {
    if (idea.endsWith(" ")) {
      setDraft(idea);
      input.current?.focus();
    } else send(idea);
  }

  return (
    <div className="app">
      <header>
        <h1>Iniviv</h1>
        <button onClick={newChat} disabled={busy || messages.length === 0}>
          New chat
        </button>
      </header>

      <main aria-live="polite">
        {messages.length === 0 && (
          <div className="welcome">
            <p>What do you need?</p>
            <div className="ideas">
              {IDEAS.map((idea) => (
                <button key={idea} onClick={() => useIdea(idea)}>
                  {idea.endsWith(" ") ? `${idea}…` : idea}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message, i) => (
          <div key={i} className={`message ${message.from}`}>
            {message.from === "iniviv" ? (
              // no images: loading one could send private text to another site
              <Markdown
                disallowedElements={["img"]}
                components={{
                  a: ({ href, children }) => (
                    <a href={href} target="_blank" rel="noreferrer">
                      {children}
                    </a>
                  ),
                }}
              >
                {message.text}
              </Markdown>
            ) : (
              message.text
            )}
          </div>
        ))}

        {pending && <Approval actions={pending} onAnswer={answer} />}
        {busy && <div className="thinking">Thinking…</div>}
        <div ref={end} />
      </main>

      <form
        onSubmit={(event) => {
          event.preventDefault();
          send(draft);
        }}
      >
        <textarea
          ref={input}
          rows={1}
          value={draft}
          aria-label="Message Iniviv"
          placeholder={pending ? "Choose Allow or Deny first" : "Message Iniviv"}
          disabled={busy || pending !== null}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            // Enter sends, Shift+Enter makes a new line
            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
              event.preventDefault();
              send(draft);
            }
          }}
        />
        <button className="primary" disabled={busy || pending !== null || !draft.trim()}>
          Send
        </button>
      </form>
    </div>
  );
}
