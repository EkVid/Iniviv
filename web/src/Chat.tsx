import { useEffect, useRef, useState } from "react";
import Markdown from "react-markdown";
import { sendApproval, sendMessage, type Action, type Event, type Stock } from "./api";
import Approval from "./Approval";
import StockChart from "./StockChart";

type Message = { from: "you" | "iniviv" | "note" | "error"; text: string; chart?: Stock };

const IDEAS = [
  "What's the major news today?",
  "Big financial news",
  "Show me Nvidia stock for the past week",
  "Open Gmail",
  "What do my notes say about ",
];

const STATUS: Record<string, string> = {
  get_news: "Checking the news…",
  get_stock: "Getting prices…",
  read_url: "Reading the page…",
  read_in_chrome: "Reading the page in Chrome…",
  search_brain: "Searching your memory…",
  notion_search: "Searching Notion…",
  notion_fetch: "Reading Notion…",
};

export default function Chat() {
  const [chatId] = useState(() => crypto.randomUUID());
  const [messages, setMessages] = useState<Message[]>([]);
  const [pending, setPending] = useState<Action[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(""); // empty while text is arriving
  const [draft, setDraft] = useState("");
  const input = useRef<HTMLTextAreaElement>(null);
  const scroller = useRef<HTMLElement>(null);
  const content = useRef<HTMLDivElement>(null);
  const following = useRef(true); // stay at the newest message?
  const lastTop = useRef(0);

  useEffect(() => {
    // runs whenever the chat gets taller: new text, a chart, an approval box
    const observer = new ResizeObserver(() => {
      const box = scroller.current!;
      if (!following.current) return;
      box.scrollTop = box.scrollHeight;
      lastTop.current = box.scrollTop;
    });
    observer.observe(content.current!);
    return () => observer.disconnect();
  }, []);

  function onScroll() {
    const { scrollTop, scrollHeight, clientHeight } = scroller.current!;
    const left = scrollHeight - scrollTop - clientHeight;
    // scrolling up stops following, scrolling down near the bottom starts it again
    if (scrollTop < lastTop.current && left > 1) following.current = false;
    if (scrollTop > lastTop.current && left < 100) following.current = true;
    lastTop.current = scrollTop;
  }

  useEffect(() => {
    if (!busy && !pending) input.current?.focus();
  }, [busy, pending]);

  const add = (message: Message) => setMessages((all) => [...all, message]);

  const addToLast = (text: string) =>
    setMessages((all) => {
      const last = all[all.length - 1];
      return [...all.slice(0, -1), { ...last, text: last.text + text }];
    });

  async function handle(events: AsyncGenerator<Event>) {
    let writing = false; // is the last message one we are still adding to?
    setBusy(true);
    setStatus("Thinking…");
    following.current = true;
    try {
      for await (const event of events) {
        if (event.type === "text") {
          if (writing) addToLast(event.text);
          else add({ from: "iniviv", text: event.text });
          writing = true;
          setStatus("");
        } else {
          writing = false;
          if (event.type === "tool") setStatus(STATUS[event.tool] ?? "Working…");
          if (event.type === "chart") add({ from: "iniviv", text: "", chart: event.chart });
          if (event.type === "approval") setPending(event.approval);
          if (event.type === "error") add({ from: "error", text: event.text });
        }
      }
    } catch (error) {
      add({ from: "error", text: (error as Error).message });
    } finally {
      setBusy(false);
      setStatus("");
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

  function useIdea(idea: string) {
    if (idea.endsWith(" ")) {
      setDraft(idea);
      input.current?.focus();
    } else send(idea);
  }

  return (
    <>
      <main ref={scroller} aria-live="polite" aria-busy={busy} onScroll={onScroll}>
        <div ref={content} className="messages">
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
              {message.chart ? (
                <StockChart stock={message.chart} />
              ) : message.from === "iniviv" ? (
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
          {status && <div className="thinking">{status}</div>}
        </div>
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
    </>
  );
}
