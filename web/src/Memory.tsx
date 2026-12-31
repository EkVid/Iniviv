import { useEffect, useState, type DragEvent } from "react";
import { addFile, addLink, listMemory, removeSaved, type Saved } from "./api";

type Problem = { name: string; reason: string };

export default function Memory() {
  const [items, setItems] = useState<Saved[] | null>(null);
  const [working, setWorking] = useState("");
  const [added, setAdded] = useState("");
  const [problems, setProblems] = useState<Problem[]>([]);
  const [link, setLink] = useState("");
  const [dragging, setDragging] = useState(false);
  const [confirming, setConfirming] = useState("");

  const fail = (name: string, error: unknown) =>
    setProblems((all) => [...all, { name, reason: (error as Error).message }]);

  const refresh = () =>
    listMemory().then(setItems, (error) => fail("Could not load memory", error));

  useEffect(() => {
    refresh();
  }, []);

  // Adds things one at a time, so one bad file doesn't stop the rest.
  async function addAll<T>(things: T[], name: (t: T) => string, add: (t: T) => Promise<unknown>) {
    if (working || things.length === 0) return;
    setProblems([]);
    setAdded("");
    let count = 0;
    for (const thing of things) {
      setWorking(`Adding ${name(thing)}…`);
      try {
        await add(thing);
        count += 1;
      } catch (error) {
        fail(name(thing), error);
      }
    }
    await refresh();
    setWorking("");
    if (count) setAdded(count === 1 ? "Added 1 item" : `Added ${count} items`);
    return count;
  }

  const addFiles = (files: FileList | null) =>
    addAll([...(files ?? [])], (file) => file.name, addFile);

  async function submitLink() {
    const url = link.trim();
    if (url && (await addAll([url], (u) => u, addLink))) setLink("");
  }

  function drop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    addFiles(event.dataTransfer.files);
  }

  async function remove(source: string) {
    setConfirming("");
    setAdded("");
    try {
      await removeSaved(source);
    } catch (error) {
      fail(title(source), error);
    }
    await refresh();
  }

  return (
    <main
      className={dragging ? "memory dragging" : "memory"}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node)) setDragging(false);
      }}
      onDrop={drop}
    >
      <label className="drop">
        <input
          type="file"
          multiple
          accept=".pdf,.md,.txt"
          disabled={working !== ""}
          onChange={(event) => {
            addFiles(event.target.files);
            event.target.value = "";
          }}
        />
        <strong>Choose files or drop them here</strong>
        <span>PDF, Markdown or text, up to 50 MB each</span>
      </label>

      <form
        onSubmit={(event) => {
          event.preventDefault();
          submitLink();
        }}
      >
        <input
          value={link}
          aria-label="Web page link"
          placeholder="Paste a web page link"
          onChange={(event) => setLink(event.target.value)}
        />
        <button className="primary" disabled={working !== "" || !link.trim()}>
          Add link
        </button>
      </form>

      <div role="status" className="note">
        {working || added}
      </div>
      {problems.map((problem, i) => (
        <div key={i} className="error" role="alert">
          {problem.name}: {problem.reason}
        </div>
      ))}

      {items === null && problems.length === 0 && <p className="note">Loading…</p>}
      {items?.length === 0 && <p className="note">Nothing saved yet.</p>}
      <ul>
        {items?.map((item) => (
          <li key={item.source}>
            <div className="saved">
              <strong title={item.source}>
                {isNote(item.source) ? item.preview : title(item.source)}
              </strong>
              <span className="note">
                {isNote(item.source)
                  ? "Note"
                  : `${item.passages} ${item.passages === 1 ? "passage" : "passages"}`}
                {item.added && `, added ${item.added}`}
              </span>
            </div>
            {confirming === item.source ? (
              <div className="buttons">
                <button className="primary" autoFocus onClick={() => remove(item.source)}>
                  Remove
                </button>
                <button onClick={() => setConfirming("")}>Keep</button>
              </div>
            ) : (
              <button
                aria-label={`Remove ${title(item.source)}`}
                onClick={() => setConfirming(item.source)}
              >
                Remove…
              </button>
            )}
          </li>
        ))}
      </ul>
    </main>
  );
}

const isNote = (source: string) => /^note \d{4}-\d{2}-\d{2} [0-9a-f]{6}$/.test(source);

// "/Users/me/notes.pdf" → "notes.pdf", but links stay whole
const title = (source: string) =>
  source.includes("://") ? source : source.split("/").pop()!;
