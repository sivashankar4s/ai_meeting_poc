import { createAudioAnalyser, ParticipantKind, Room, RoomEvent, Track } from "livekit-client";
import type { Entry } from "../pages/transcript";
import type { RoomEvent_ } from "../types/session";

export interface RoomHandlers {
  onAgentPresent(): void;
  onEvent(event: RoomEvent_): void;
  onTranscript(entry: Entry): void;
  onReconnecting(): void;
  onReconnected(): void;
  onDisconnected(): void;
  onAudioBlocked(blocked: boolean): void;
  onVoice(voice: VoiceLevel | null): void;
  onVoiceUnavailable(): void;
}

export interface VoiceLevel {
  /** How loud the interviewer is right now, 0..1. */
  level(): number;
  close(): void;
}

// the library's defaults are meant for a speaking indicator and would hold the mouth open
const ANALYSER = { fftSize: 512, smoothingTimeConstant: 0.3, minDecibels: -90, maxDecibels: -10 };

export function listenTo(track: Parameters<typeof createAudioAnalyser>[0]) {
  const { calculateVolume, analyser, cleanup } = createAudioAnalyser(track, ANALYSER);
  return {
    level: calculateVolume,
    close: () => void cleanup(),
    resume: () => (analyser.context as AudioContext).resume(), // needed if the browser suspended it
  };
}

export interface RoomClient {
  connect(url: string, token: string): Promise<void>;
  disconnect(): Promise<void>;
  startAudio(): Promise<void>;
  retrySpeech(): Promise<void>;
}

export function createRoom(handlers: RoomHandlers): RoomClient {
  const room = new Room();
  const elements: HTMLMediaElement[] = [];
  let voice: { track: Track; source: ReturnType<typeof listenTo> } | undefined;
  const dropVoice = () => {
    if (!voice) return;
    voice.source.close();
    voice = undefined;
    handlers.onVoice(null);
  };
  room
    .on(RoomEvent.ParticipantConnected, (p) => {
      if (p.kind === ParticipantKind.AGENT) handlers.onAgentPresent();
    })
    .on(RoomEvent.TrackSubscribed, (track, _publication, participant) => {
      if (track.kind !== Track.Kind.Audio) return;
      const element = track.attach();
      elements.push(element);
      document.body.appendChild(element);
      if (participant.kind !== ParticipantKind.AGENT) return;
      dropVoice();
      try {
        voice = { track, source: listenTo(track as Parameters<typeof listenTo>[0]) };
        handlers.onVoice(voice.source);
      } catch {
        handlers.onVoiceUnavailable(); // the sound still plays
      }
    })
    .on(RoomEvent.TrackUnsubscribed, (track) => {
      if (voice?.track === track) dropVoice();
    })
    .on(RoomEvent.DataReceived, (payload, _participant, _kind, topic) => {
      if (topic === "interview.events") handlers.onEvent(JSON.parse(new TextDecoder().decode(payload)));
    })
    .on(RoomEvent.Reconnecting, () => handlers.onReconnecting())
    .on(RoomEvent.Reconnected, () => handlers.onReconnected())
    .on(RoomEvent.AudioPlaybackStatusChanged, () => handlers.onAudioBlocked(!room.canPlaybackAudio))
    .on(RoomEvent.Disconnected, () => {
      elements.splice(0).forEach((e) => e.remove());
      dropVoice();
      handlers.onDisconnected();
    });

  room.registerTextStreamHandler("lk.transcription", (reader, from) => {
    const attributes = reader.info.attributes ?? {};
    const id = attributes["lk.segment_id"] ?? reader.info.id;
    const speaker = from.identity.startsWith("candidate-") ? "You" : "Interviewer";
    const final = attributes["lk.transcription_final"] === "true";
    reader.readAll().then(
      (text) => handlers.onTranscript({ id, speaker, text, final }),
      () => {}, // the room closed mid-line; what was already shown stays
    );
  });

  return {
    async connect(url, token) {
      await room.connect(url, token);
      await room.localParticipant.setMicrophoneEnabled(true);
      const agentHere = [...room.remoteParticipants.values()].some((p) => p.kind === ParticipantKind.AGENT);
      if (agentHere) handlers.onAgentPresent();
      handlers.onAudioBlocked(!room.canPlaybackAudio);
    },
    disconnect: () => room.disconnect(),
    async startAudio() {
      await room.startAudio();
      await voice?.source.resume();
    },
    async retrySpeech() {
      const agent = [...room.remoteParticipants.values()].find((p) => p.kind === ParticipantKind.AGENT);
      if (agent) await room.localParticipant.performRpc({ destinationIdentity: agent.identity, method: "retry_speech", payload: "" });
    },
  };
}

export async function requestMic(): Promise<void> {
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  stream.getTracks().forEach((t) => t.stop());
}
