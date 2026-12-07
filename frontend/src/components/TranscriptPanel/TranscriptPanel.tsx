import type { Entry } from "../../pages/transcript";

export function TranscriptPanel({ entries, notice }: { entries: Entry[]; notice: string }) {
  return (
    <div className="transcript">
      <h2>Transcript</h2>
      {notice && <p role="alert">{notice}</p>}
      {entries.length === 0 && <p>Nothing transcribed yet.</p>}
      <ol aria-live="polite">
        {entries.map((e) => (
          <li key={e.id} className={e.final ? undefined : "interim"}>
            <strong>{e.speaker}: </strong>
            <span>{e.text}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}
