import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Avatar } from "../src/components/Avatar/Avatar";
import { FULL, nextOpening, SILENCE } from "../src/components/Avatar/mouth";
import { InterviewRoom } from "../src/components/InterviewRoom/InterviewRoom";
import { JoinFlow } from "../src/pages/joinMachine";
import type { RoomHandlers, VoiceLevel } from "../src/services/room";
import { fakeCamera } from "./fakeCamera";

const FRAME = 16;
const UNAVAILABLE = "The animated interviewer is not available. The interview continues with voice and text.";

function after(start: number, level: number, ms: number) {
  let opening = start;
  for (let t = 0; t < ms; t += FRAME) opening = nextOpening(opening, level, FRAME);
  return opening;
}

describe("mouth opening", () => {
  it("stays closed in silence and background noise", () => {
    expect(after(0, 0, 500)).toBe(0);
    expect(after(0, SILENCE, 500)).toBe(0);
  });

  it("opens quickly on speech and never beyond fully open", () => {
    expect(after(0, FULL, 100)).toBeGreaterThan(0.9);
    expect(after(0, 1, 1000)).toBeLessThanOrEqual(1);
    expect(after(0, (SILENCE + FULL) / 2, 500)).toBeCloseTo(0.5, 1);
  });

  it("closes within 0.2 s of silence, also after a long gap between frames", () => {
    expect(after(1, 0, 200)).toBe(0);
    expect(nextOpening(1, 0, 5000)).toBe(0);
  });

  it("ignores unusable readings", () => {
    expect(nextOpening(0, Number.NaN, FRAME)).toBe(0);
    expect(nextOpening(0.5, 1, -5)).toBe(0.5);
  });
});

describe("Avatar", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => {
    cleanup();
    vi.useRealTimers();
  });

  const mouth = () => Number(screen.getByTestId("mouth").getAttribute("ry"));
  const stand_in = (value: () => number): VoiceLevel => ({ level: value, close: () => {} });

  it("is labelled and rests with its mouth closed before any voice", () => {
    render(<Avatar voice={null} unavailable={false} />);
    expect(screen.getByText("AI interviewer")).toBeTruthy();
    const closed = mouth();
    act(() => void vi.advanceTimersByTime(500));
    expect(mouth()).toBe(closed);
  });

  it("moves with the voice and closes when it stops", () => {
    let level = 0;
    render(<Avatar voice={stand_in(() => level)} unavailable={false} />);
    const closed = mouth();
    level = FULL;
    act(() => void vi.advanceTimersByTime(150));
    expect(mouth()).toBeGreaterThan(closed + 5);
    level = 0;
    act(() => void vi.advanceTimersByTime(250));
    expect(mouth()).toBe(closed);
  });

  it("closes the mouth when the voice goes away", () => {
    const voice = stand_in(() => FULL);
    const view = render(<Avatar voice={voice} unavailable={false} />);
    act(() => void vi.advanceTimersByTime(150));
    const open = mouth();
    view.rerender(<Avatar voice={null} unavailable={false} />);
    expect(mouth()).toBeLessThan(open);
  });

  it("says when the character is unavailable", () => {
    render(<Avatar voice={null} unavailable />);
    expect(screen.getByText(UNAVAILABLE)).toBeTruthy();
    expect(screen.queryByTestId("mouth")).toBeNull();
  });
});

describe("join flow and interviewer voice", () => {
  afterEach(cleanup);

  async function live() {
    let handlers!: RoomHandlers;
    const room = { connect: vi.fn(async () => {}), disconnect: vi.fn(async () => {}), startAudio: vi.fn(async () => {}), retrySpeech: vi.fn(async () => {}) };
    const flow = new JoinFlow({
      api: {
        createSession: async () => ({ id: "s" }),
        join: async () => ({ livekit_url: "ws://x", token: "t" }),
        getSession: async () => ({ status: "COMPLETED", end_reason: null }),
        end: async () => {},
      },
      requestMic: async () => {},
      requestCamera: async () => fakeCamera(),
      createRoom: (h) => ((handlers = h), room),
    });
    await flow.start({ profileId: "p", candidateRef: "c", consent: true });
    handlers.onAgentPresent();
    return { flow, h: handlers };
  }

  it("stores and clears the voice", async () => {
    const { flow, h } = await live();
    const voice = { level: () => 0, close: () => {} };
    h.onVoice(voice);
    expect(flow.state.voice).toBe(voice);
    h.onVoice(null);
    expect(flow.state.voice).toBeNull();
  });

  it("keeps the interview going when the character is unavailable", async () => {
    const { flow, h } = await live();
    h.onEvent({ type: "question", question_id: "q", text: "What is the JVM?", is_followup: false, index: 1, total: 5 });
    h.onVoiceUnavailable();
    expect(flow.state.screen).toBe("live");
    render(<InterviewRoom state={flow.state} onLeave={() => {}} onStartAudio={() => {}} onRetrySpeech={() => {}} onRestoreCamera={() => {}} />);
    expect(screen.getByText(UNAVAILABLE)).toBeTruthy();
    expect(screen.getByText("What is the JVM?")).toBeTruthy();
  });
});
