import type { State } from "../../pages/joinMachine";
import { Avatar } from "../Avatar/Avatar";
import { InterviewControls } from "../InterviewControls/InterviewControls";
import { SelfView } from "../SelfView/SelfView";
import { TranscriptPanel } from "../TranscriptPanel/TranscriptPanel";
import { QuestionView } from "./QuestionView";

const STATUS: Partial<Record<State["screen"], string>> = {
  requesting_mic: "Waiting for microphone and camera permission…",
  connecting: "Connecting…",
  waiting_for_agent: "Waiting for the AI interviewer…",
  live: "Connected to the AI interviewer.",
  reconnecting: "Connection problem. Reconnecting…",
};

interface Props {
  state: State;
  onLeave: () => void;
  onStartAudio: () => void;
  onRetrySpeech: () => void;
  onRestoreCamera: () => void;
}

export function InterviewRoom({ state, onLeave, onStartAudio, onRetrySpeech, onRestoreCamera }: Props) {
  const inRoom = ["waiting_for_agent", "live", "reconnecting"].includes(state.screen);
  return (
    <section>
      <p role="status">{STATUS[state.screen] ?? state.message}</p>
      {inRoom && (
        <>
          <div className="stage">
            <Avatar voice={state.voice} unavailable={state.avatarUnavailable} />
            {state.camera && <SelfView camera={state.camera} lost={state.cameraLost} error={state.cameraError} onRestore={onRestoreCamera} />}
          </div>
          {state.question && <QuestionView question={state.question} speechFailed={state.speechFailed} onRetry={onRetrySpeech} />}
          <p>{state.micDetected ? "✓ Microphone detected." : "Say something to test your microphone."}</p>
          {state.audioBlocked && <button type="button" onClick={onStartAudio}>Enable sound</button>}
          <InterviewControls onLeave={onLeave} />
        </>
      )}
      {(inRoom || state.transcript.length > 0) && <TranscriptPanel entries={state.transcript} notice={state.notice} />}
      {state.screen === "ended" && state.sessionId && (
        <p>
          Session {state.sessionId} ·{" "}
          <a href={`/report/${state.sessionId}`} target="_blank" rel="noreferrer">View report</a>
        </p>
      )}
      {["refused", "agent_unavailable", "ended"].includes(state.screen) && (
        <button type="button" onClick={() => location.reload()}>Start a new session</button>
      )}
    </section>
  );
}
