import type { Action } from "./api";

const TITLES: Record<string, string> = {
  open_url: "Open this website?",
  read_url: "Read this website?",
  read_in_chrome: "Read this page in your Chrome, signed in as you?",
  remember: "Save this to memory?",
  add_to_brain: "Add this to memory?",
};

type Props = { actions: Action[]; onAnswer: (allow: boolean) => void };

export default function Approval({ actions, onAnswer }: Props) {
  return (
    <section className="approval" aria-label="Approval needed">
      {actions.map((action, i) => (
        <div key={i}>
          <h2>{TITLES[action.name] ?? `Run ${action.name}?`}</h2>
          {Object.entries(action.args).map(([key, value]) => (
            <p key={key} className="detail">
              {String(value)}
            </p>
          ))}
        </div>
      ))}
      <div className="buttons">
        <button className="primary" onClick={() => onAnswer(true)}>
          Allow
        </button>
        <button onClick={() => onAnswer(false)}>Deny</button>
      </div>
    </section>
  );
}
