import { useEffect, useRef } from "react";
import type { CameraHandle } from "../../services/camera";

interface Props {
  camera: CameraHandle;
  lost: boolean;
  error: string;
  onRestore: () => void;
}

export function SelfView({ camera, lost, error, onRestore }: Props) {
  const video = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    if (video.current) video.current.srcObject = camera.stream;
  }, [camera]);
  return (
    <figure className="self-view">
      <video ref={video} autoPlay muted playsInline aria-label="Your camera" />
      <figcaption>You</figcaption>
      {lost && (
        <>
          <p role="alert">Your camera stopped. Turn it back on to continue on video.</p>
          {error && <p>{error}</p>}
          <button type="button" onClick={onRestore}>Turn camera back on</button>
        </>
      )}
    </figure>
  );
}
