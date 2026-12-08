import { useEffect, useState, useSyncExternalStore, type FormEvent } from "react";
import { InterviewRoom } from "../components/InterviewRoom/InterviewRoom";
import { api } from "../services/api";
import { requestCamera } from "../services/camera";
import { createRoom, requestMic } from "../services/room";
import type { Profile } from "../types/session";
import { JoinFlow } from "./joinMachine";

export function JoinPage() {
  const [flow] = useState(() => new JoinFlow({ api, requestMic, requestCamera, createRoom }));
  const state = useSyncExternalStore(flow.subscribe, flow.getState);
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [profileId, setProfileId] = useState("");
  const [candidateRef, setCandidateRef] = useState("");
  const [consent, setConsent] = useState(false);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    api.profiles().then(
      (list) => {
        setProfiles(list);
        setProfileId(list[0]?.id ?? "");
      },
      (e: Error) => setLoadError(e.message),
    );
  }, []);

  function submit(event: FormEvent) {
    event.preventDefault();
    void flow.start({ profileId, candidateRef: candidateRef.trim(), consent });
  }

  if (state.screen === "mic_denied") {
    return (
      <section>
        <p role="alert">Microphone access was blocked. Allow it in your browser's site settings, then retry.</p>
        <button type="button" onClick={() => void flow.retry()}>Retry</button>
      </section>
    );
  }
  if (state.screen === "camera_unavailable") {
    return (
      <section>
        <p role="alert">{state.message}</p>
        <button type="button" onClick={() => void flow.retry()}>Retry</button>
      </section>
    );
  }
  if (state.screen !== "pre_join") {
    return <InterviewRoom state={state} onLeave={() => void flow.leave()} onStartAudio={() => void flow.startAudio()} onRetrySpeech={() => void flow.retrySpeech()} onRestoreCamera={() => void flow.restoreCamera()} />;
  }
  return (
    <form onSubmit={submit}>
      {loadError && <p role="alert">{loadError}</p>}
      <label>
        Interview profile
        <select value={profileId} onChange={(e) => setProfileId(e.target.value)}>
          {profiles.map((p) => (
            <option key={p.id} value={p.id}>{p.name}</option>
          ))}
        </select>
      </label>
      <label>
        Test identifier (not a real name)
        <input value={candidateRef} maxLength={64} required onChange={(e) => setCandidateRef(e.target.value)} />
      </label>
      <p>Your voice is processed by AI services during this interview. Use test data only.</p>
      <p>A camera is required. Your video is shown only to you. It is not stored, analysed or sent anywhere.</p>
      <label className="consent">
        <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
        I agree to my voice being processed by AI services.
      </label>
      <button type="submit" disabled={!consent || !profileId || !candidateRef.trim()}>Join Interview</button>
    </form>
  );
}
