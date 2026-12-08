import { useEffect, useRef } from "react";
import type { VoiceLevel } from "../../services/room";
import { nextOpening } from "./mouth";

const CLOSED = 2;
const OPEN = 16;

interface Props {
  voice: VoiceLevel | null;
  unavailable: boolean;
}

/** The interviewer character. Only its mouth moves, and only with the voice: never with an assessment. */
export function Avatar({ voice, unavailable }: Props) {
  const mouth = useRef<SVGEllipseElement>(null);

  useEffect(() => {
    // set on the element, not through state: this runs every frame
    const show = (opening: number) => mouth.current?.setAttribute("ry", String(CLOSED + opening * (OPEN - CLOSED)));
    show(0);
    if (!voice) return;
    let opening = 0;
    let last = performance.now();
    let frame = requestAnimationFrame(function draw(now) {
      opening = nextOpening(opening, voice.level(), now - last);
      last = now;
      show(opening);
      frame = requestAnimationFrame(draw);
    });
    return () => cancelAnimationFrame(frame);
  }, [voice, unavailable]);

  if (unavailable) {
    return <p>The animated interviewer is not available. The interview continues with voice and text.</p>;
  }
  return (
    <figure className="avatar">
      <svg viewBox="0 0 200 200" role="img" aria-label="Animated interviewer">
        <rect className="body" x="45" y="165" width="110" height="60" rx="30" />
        <circle className="head" cx="100" cy="95" r="75" />
        <circle className="eye" cx="72" cy="78" r="8" />
        <circle className="eye" cx="128" cy="78" r="8" />
        <ellipse ref={mouth} data-testid="mouth" className="mouth" cx="100" cy="130" rx="24" ry={CLOSED} />
      </svg>
      <figcaption>AI interviewer</figcaption>
    </figure>
  );
}
