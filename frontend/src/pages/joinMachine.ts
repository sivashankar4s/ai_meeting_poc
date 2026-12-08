import { ApiError } from "../services/api";
import type { CameraHandle } from "../services/camera";
import type { RoomClient, RoomHandlers, VoiceLevel } from "../services/room";
import type { EndReason, Question, SessionStatus } from "../types/session";
import { applySegment, type Entry } from "./transcript";

export const AGENT_TIMEOUT_MS = 20_000;

export type Screen =
  | "pre_join" | "requesting_mic" | "connecting" | "waiting_for_agent" | "live"
  | "mic_denied" | "camera_unavailable" | "reconnecting" | "refused" | "agent_unavailable" | "ended";

export interface State {
  screen: Screen;
  message: string;
  micDetected: boolean;
  audioBlocked: boolean;
  transcript: Entry[];
  notice: string;
  question: Question | null;
  speechFailed: boolean;
  sessionId: string | null;
  voice: VoiceLevel | null;
  avatarUnavailable: boolean;
  camera: CameraHandle | null;
  cameraLost: boolean;
  cameraError: string;
}

export interface JoinInput {
  profileId: string;
  candidateRef: string;
  consent: boolean;
}

export interface Deps {
  api: {
    createSession(profileId: string, candidateRef: string): Promise<{ id: string }>;
    join(id: string): Promise<{ livekit_url: string; token: string }>;
    getSession(id: string): Promise<{ status: SessionStatus | string; end_reason: string | null }>;
    end(id: string, reason: EndReason): Promise<void>;
  };
  requestMic(): Promise<void>;
  requestCamera(): Promise<CameraHandle>;
  createRoom(handlers: RoomHandlers): RoomClient;
}

const initial: State = { screen: "pre_join", message: "", micDetected: false, audioBlocked: false, transcript: [], notice: "", question: null, speechFailed: false, sessionId: null, voice: null, avatarUnavailable: false, camera: null, cameraLost: false, cameraError: "" };

const END_MESSAGES: Record<string, string> = {
  all_questions_done: "The interview is complete. Thank you.",
  time_expired: "Time is up. The interview is complete.",
  stt_failed: "The interview stopped because of a technical problem. Your answers are saved.",
  internal_error: "The interview stopped because of a technical problem. Your answers are saved.",
  agent_restarted: "The interview stopped because of a technical problem. Your answers are saved.",
  connection_lost: "The connection was lost.",
  provider_setup_failed: "The interview could not start because a speech or AI service is not set up correctly.",
};
const CAMERA_MESSAGES: Record<string, string> = {
  NotAllowedError: "Camera access was blocked. Allow it in your browser's site settings, then retry.",
  NotFoundError: "No camera was found. Connect one, then retry.",
  NotReadableError: "Your camera is being used by another application. Close it, then retry.",
};
const cameraMessage = (error: unknown) =>
  CAMERA_MESSAGES[(error as Error)?.name] ?? "Your camera could not be started. Check it, then retry.";
const FINISHED: Screen[] = ["refused", "agent_unavailable", "ended"];

export class JoinFlow {
  state: State = initial;
  private listeners = new Set<() => void>();
  private input?: JoinInput;
  private sessionId?: string;
  private room?: RoomClient;
  private timer?: ReturnType<typeof setTimeout>;
  private agentPresent = false;
  private restoring = false;

  constructor(private deps: Deps) {}

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  };

  getState = () => this.state;

  private set(patch: Partial<State>) {
    this.state = { ...this.state, ...patch };
    // one place releases the camera, however the interview finished
    if (this.finished && this.state.camera) {
      this.state.camera.stop();
      this.state = { ...this.state, camera: null, cameraLost: false, cameraError: "" };
    }
    this.listeners.forEach((l) => l());
  }

  private get finished() {
    return FINISHED.includes(this.state.screen);
  }

  async start(input: JoinInput): Promise<void> {
    if (!input.consent || !["pre_join", "mic_denied", "camera_unavailable"].includes(this.state.screen)) return;
    this.input = input;
    this.set({ screen: "requesting_mic", message: "" });
    try {
      await this.deps.requestMic(); // before any server call, so a denial leaves no trace
    } catch {
      this.set({ screen: "mic_denied" });
      return;
    }
    try {
      this.useCamera(await this.deps.requestCamera());
    } catch (error) {
      this.set({ screen: "camera_unavailable", message: cameraMessage(error) });
      return;
    }
    this.set({ screen: "connecting" });
    try {
      this.sessionId ??= (await this.deps.api.createSession(input.profileId, input.candidateRef)).id;
      this.set({ sessionId: this.sessionId });
      const { livekit_url, token } = await this.deps.api.join(this.sessionId);
      this.room = this.deps.createRoom(this.handlers());
      await this.room.connect(livekit_url, token);
    } catch (error) {
      await this.room?.disconnect();
      this.set({
        screen: "refused",
        message: error instanceof ApiError ? error.message : "Could not connect to the interview room.",
      });
      return;
    }
    if (this.agentPresent) return;
    this.set({ screen: "waiting_for_agent" });
    this.timer = setTimeout(() => void this.agentTimedOut(), AGENT_TIMEOUT_MS);
  }

  retry(): Promise<void> {
    return this.input ? this.start(this.input) : Promise.resolve();
  }

  async leave(): Promise<void> {
    clearTimeout(this.timer);
    this.set({ screen: "ended", message: "You ended the interview." });
    try {
      if (this.sessionId) await this.deps.api.end(this.sessionId, "candidate");
    } catch {
      this.set({ message: "You left, but the server could not be told." });
    }
    await this.room?.disconnect();
  }

  restoreCamera = async () => {
    if (this.restoring || this.finished) return;
    this.restoring = true;
    try {
      const camera = await this.deps.requestCamera();
      if (this.finished) camera.stop(); // the interview ended while the browser was asking
      else this.useCamera(camera);
    } catch (error) {
      this.set({ cameraError: cameraMessage(error) });
    } finally {
      this.restoring = false;
    }
  };

  private useCamera(camera: CameraHandle) {
    this.state.camera?.stop();
    this.set({ camera, cameraLost: false, cameraError: "" });
    camera.onChange((cameraLost) => {
      if (this.state.camera === camera) this.set({ cameraLost });
    });
  }

  retrySpeech = async () => {
    this.set({ speechFailed: false });
    await this.room?.retrySpeech();
  };

  startAudio = async () => {
    await this.room?.startAudio();
    this.set({ audioBlocked: false });
  };

  private async agentTimedOut() {
    this.set({ screen: "agent_unavailable", message: "The AI interviewer did not arrive." });
    try {
      await this.deps.api.end(this.sessionId!, "agent_unavailable");
    } catch {
      /* the message is already shown */
    }
    await this.room?.disconnect();
  }

  private handlers(): RoomHandlers {
    return {
      onAgentPresent: () => {
        this.agentPresent = true;
        clearTimeout(this.timer);
        if (!this.finished) this.set({ screen: "live" });
      },
      onEvent: (event) => {
        if (event.type === "mic_detected") this.set({ micDetected: true });
        if (event.type === "question") {
          const { type: _, ...question } = event;
          this.set({ question, speechFailed: false });
        }
        if (event.type === "tts_failed") {
          // spoken lines reach the transcript by themselves; a line that was not spoken does not
          const entry: Entry = { id: `unspoken-${this.state.transcript.length}`, speaker: "Interviewer", text: event.text, final: true };
          this.set({ speechFailed: true, transcript: applySegment(this.state.transcript, entry) });
        }
        if (event.type === "error" && event.code === "stt_failed") {
          this.set({ notice: "Transcription stopped working. What was already captured is saved." });
        }
      },
      onTranscript: (entry) => this.set({ transcript: applySegment(this.state.transcript, entry) }),
      onReconnecting: () => {
        if (!this.finished) this.set({ screen: "reconnecting" });
      },
      onReconnected: () => {
        if (!this.finished) this.set({ screen: this.agentPresent ? "live" : "waiting_for_agent" });
      },
      onDisconnected: () => void this.disconnected(),
      onAudioBlocked: (audioBlocked) => this.set({ audioBlocked }),
      onVoice: (voice) => this.set(voice ? { voice, avatarUnavailable: false } : { voice }),
      onVoiceUnavailable: () => this.set({ voice: null, avatarUnavailable: true }),
    };
  }

  private async disconnected() {
    if (this.finished) return;
    clearTimeout(this.timer);
    let reason: string | null = null;
    try {
      reason = (await this.deps.api.getSession(this.sessionId!)).end_reason;
    } catch {
      reason = "connection_lost";
    }
    const message = reason === null ? "The connection was lost." : END_MESSAGES[reason] ?? "The interview has ended.";
    this.set({ screen: "ended", message });
  }
}
