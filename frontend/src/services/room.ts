import { ParticipantKind, Room, RoomEvent, Track } from "livekit-client";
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
  room
    .on(RoomEvent.ParticipantConnected, (p) => {
      if (p.kind === ParticipantKind.AGENT) handlers.onAgentPresent();
    })
    .on(RoomEvent.TrackSubscribed, (track) => {
      if (track.kind !== Track.Kind.Audio) return;
      const element = track.attach();
      elements.push(element);
      document.body.appendChild(element);
    })
    .on(RoomEvent.DataReceived, (payload, _participant, _kind, topic) => {
      if (topic === "interview.events") handlers.onEvent(JSON.parse(new TextDecoder().decode(payload)));
    })
    .on(RoomEvent.Reconnecting, () => handlers.onReconnecting())
    .on(RoomEvent.Reconnected, () => handlers.onReconnected())
    .on(RoomEvent.AudioPlaybackStatusChanged, () => handlers.onAudioBlocked(!room.canPlaybackAudio))
    .on(RoomEvent.Disconnected, () => {
      elements.splice(0).forEach((e) => e.remove());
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
    startAudio: () => room.startAudio(),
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
