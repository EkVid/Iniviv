import { useState } from "react";
import Chat from "./Chat";
import Memory from "./Memory";

export default function App() {
  const [page, setPage] = useState<"chat" | "memory">("chat");
  const [chatNumber, setChatNumber] = useState(1);

  function newChat() {
    setChatNumber((n) => n + 1);
    setPage("chat");
  }

  return (
    <div className="app">
      <header>
        <h1>Iniviv</h1>
        <nav>
          {(["chat", "memory"] as const).map((name) => (
            <button
              key={name}
              aria-current={page === name ? "page" : undefined}
              onClick={() => setPage(name)}
            >
              {name === "chat" ? "Chat" : "Memory"}
            </button>
          ))}
        </nav>
        <button onClick={newChat}>New chat</button>
      </header>

      {/* hidden, not removed, so the conversation is still there when you return */}
      <div className="page" hidden={page !== "chat"}>
        {/* a new key makes React start over with an empty Chat */}
        <Chat key={chatNumber} />
      </div>
      {page === "memory" && <Memory />}
    </div>
  );
}
