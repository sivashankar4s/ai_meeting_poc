import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { QuestionView } from "../src/components/InterviewRoom/QuestionView";
import { JoinFlow } from "../src/pages/joinMachine";
import type { RoomHandlers } from "../src/services/room";
import { fakeCamera } from "./fakeCamera";

async function live(endReason: string | null = "all_questions_done") {
  let handlers!: RoomHandlers;
  const room = { connect: vi.fn(async () => {}), disconnect: vi.fn(async () => {}), startAudio: vi.fn(async () => {}), retrySpeech: vi.fn(async () => {}) };
  const flow = new JoinFlow({
    api: {
      createSession: async () => ({ id: "s" }),
      join: async () => ({ livekit_url: "ws://x", token: "t" }),
      getSession: async () => ({ status: "COMPLETED", end_reason: endReason }),
      end: async () => {},
    },
    requestMic: async () => {},
    requestCamera: async () => fakeCamera(),
    createRoom: (h) => ((handlers = h), room),
  });
  await flow.start({ profileId: "p", candidateRef: "c", consent: true });
  handlers.onAgentPresent();
  return { flow, room, h: handlers };
}

const question = { type: "question" as const, question_id: "q", text: "What is the JVM?", is_followup: false, index: 2, total: 5 };

describe("interview questions", () => {
  afterEach(cleanup);

  it("keeps the current question and shows progress", async () => {
    const { flow, h } = await live();
    h.onEvent(question);
    expect(flow.state.question?.text).toBe("What is the JVM?");
    render(<QuestionView question={flow.state.question!} speechFailed={false} onRetry={() => {}} />);
    expect(screen.getByText("Question 2 of 5")).toBeTruthy();
    cleanup();
    render(<QuestionView question={{ ...question, is_followup: true }} speechFailed={false} onRetry={() => {}} />);
    expect(screen.getByText("Question 2 of 5 · follow-up")).toBeTruthy();
  });

  it("offers a retry when speech fails and adds the text to the transcript once", async () => {
    const { flow, room, h } = await live();
    h.onEvent(question);
    h.onEvent({ type: "tts_failed", text: "What is the JVM?" });
    expect(flow.state.speechFailed).toBe(true);
    expect(flow.state.transcript.map((e) => e.text)).toEqual(["What is the JVM?"]);
    const retry = vi.fn();
    render(<QuestionView question={flow.state.question!} speechFailed onRetry={retry} />);
    fireEvent.click(screen.getByRole("button", { name: "Play again" }));
    expect(retry).toHaveBeenCalled();
    await flow.retrySpeech();
    expect(room.retrySpeech).toHaveBeenCalled();
    h.onEvent(question);
    expect(flow.state.speechFailed).toBe(false);
  });

  it("does not duplicate spoken repeat requests", async () => {
    const { flow, h } = await live();
    h.onEvent({ type: "repeat_request", text: "Could you repeat it?" });
    expect(flow.state.transcript).toEqual([]);
  });

  it.each([
    ["all_questions_done", /interview is complete/i],
    ["time_expired", /time is up/i],
    ["stt_failed", /technical problem/i],
    ["provider_setup_failed", /could not start/i],
    ["connection_lost", /connection was lost/i],
  ])("explains the end reason %s", async (reason, message) => {
    const { flow, h } = await live(reason);
    h.onDisconnected();
    await new Promise((r) => setTimeout(r, 0));
    expect(flow.state.screen).toBe("ended");
    expect(flow.state.message).toMatch(message);
  });
});
