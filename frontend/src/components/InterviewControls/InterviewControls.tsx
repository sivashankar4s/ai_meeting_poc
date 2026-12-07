export function InterviewControls({ onLeave }: { onLeave: () => void }) {
  return <button type="button" onClick={onLeave}>End interview</button>;
}
