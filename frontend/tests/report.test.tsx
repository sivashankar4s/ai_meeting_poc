import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { InterviewRoom } from "../src/components/InterviewRoom/InterviewRoom";
import { ReportPage } from "../src/pages/ReportPage";
import type { Report } from "../src/types/report";

const capability = (cost: number | null, unknown = 0) => ({ calls: 2, unknown_cost_calls: unknown, units: {}, avg_latency_ms: 100, cost_usd: cost });

const report: Report = {
  session: { id: "s1", candidate_ref: "c-1", status: "COMPLETED", end_reason: "all_questions_done", duration_seconds: 125, role: "Senior Java Developer" },
  profile: { role: "Senior Java Developer", experience_years: 8, topics: ["JVM"] },
  questions: [
    { question_id: "q1", question: "What is the JVM?", topic: "JVM", status: "ANSWERED", answers: [{ turn_id: "t", text: "A virtual machine" }], followups: [],
      evaluations: [{ id: "e", is_followup: false, source: "interview", assessment: "PARTIALLY_CORRECT", demonstrated_concepts: ["Runs bytecode"], missing_concepts: ["Garbage collection"], rationale: "Brief.", answer_turn_ids: ["t"], error: null, model: "m" }] },
    { question_id: "q2", question: "What is a Future?", topic: "Threads", status: "NOT_ASKED", answers: [], followups: [], evaluations: [] },
  ],
  transcript: [{ sequence: 1, speaker: "INTERVIEWER", kind: "GREETING", text: "Hello" }],
  usage: { by_capability: { STT: capability(0.0061), LLM: capability(0.014, 1), TTS: capability(null, 2) }, total_cost_usd: 0.0201, cost_complete: false, pricing_as_of: "2026-12-07" },
  latency: { turns: 3, p90_ms: 900 },
  failures: [],
  assumptions: ["Estimates, not invoices."],
  notice: "AI-generated assessment; not for hiring decisions.",
};

describe("report page", () => {
  afterEach(cleanup);

  it("shows questions, assessments and costs by capability", async () => {
    render(<ReportPage sessionId="s1" load={async () => report} />);
    expect(await screen.findByText("AI-generated assessment; not for hiring decisions.")).toBeTruthy();
    expect(screen.getByText("Partially correct")).toBeTruthy();
    expect(screen.getByText("Not asked")).toBeTruthy();
    const table = screen.getByRole("table");
    for (const name of ["Speech-to-text", "LLM", "Text-to-speech", "Total"]) expect(within(table).getByText(name)).toBeTruthy();
    expect(within(table).getByText("unknown")).toBeTruthy();
    expect(within(table).getByText("at least $0.0201")).toBeTruthy();
  });

  it("shows an error", async () => {
    render(<ReportPage sessionId="x" load={async () => { throw new Error("Session not found."); }} />);
    expect((await screen.findByRole("alert")).textContent).toBe("Session not found.");
  });
});

describe("report link", () => {
  afterEach(cleanup);

  it("is offered when an interview has ended", () => {
    const state = { screen: "ended" as const, message: "Done.", micDetected: true, audioBlocked: false,
      transcript: [], notice: "", question: null, speechFailed: false, sessionId: "abc",
      voice: null, avatarUnavailable: false, camera: null, cameraLost: false, cameraError: "" };
    render(<InterviewRoom state={state} onLeave={() => {}} onStartAudio={() => {}} onRetrySpeech={() => {}} onRestoreCamera={() => {}} />);
    expect(screen.getByRole("link", { name: "View report" }).getAttribute("href")).toBe("/report/abc");
  });
});
