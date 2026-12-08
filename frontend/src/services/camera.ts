// The candidate's camera. The video stays in this page: it is never published to the room or recorded.
export interface CameraHandle {
  stream: MediaStream;
  /** `lost` is true while the camera delivers no video. */
  onChange(listener: (lost: boolean) => void): void;
  stop(): void;
}

export async function requestCamera(): Promise<CameraHandle> {
  const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
  const [track] = stream.getVideoTracks();
  let report: (lost: boolean) => void = () => {};
  track.onended = () => report(true); // unplugged, or permission withdrawn
  track.onmute = () => report(true); // paused by the system or driver
  track.onunmute = () => report(false);
  return {
    stream,
    onChange(listener) {
      report = listener;
      if (track.readyState === "ended" || track.muted) listener(true); // lost before anyone listened
    },
    stop() {
      report = () => {};
      stream.getTracks().forEach((t) => t.stop());
    },
  };
}
