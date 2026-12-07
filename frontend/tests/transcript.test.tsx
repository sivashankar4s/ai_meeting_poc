import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { TranscriptPanel } from "../src/components/TranscriptPanel/TranscriptPanel";
import { applySegment, type Entry } from "../src/pages/transcript";

const seg = (id: string, text: string, final: boolean, speaker: Entry["speaker"] = "You") => ({ id, text, final, speaker });

describe("transcript", () => {
  afterEach(cleanup);

  it("replaces interim text with final text and keeps order", () => {
    let list: Entry[] = [];
    list = applySegment(list, seg("a", "hel", false));
    list = applySegment(list, seg("b", "second", false));
    list = applySegment(list, seg("a", "hello", true));
    list = applySegment(list, seg("a", "late interim", false));
    expect(list.map((e) => [e.id, e.text, e.final])).toEqual([["a", "hello", true], ["b", "second", false]]);
  });

  it("ignores empty text and shows speakers and the failure notice", () => {
    expect(applySegment([], seg("a", "  ", false))).toEqual([]);
    render(<TranscriptPanel entries={[seg("a", "hello", true), seg("r", "Please repeat.", true, "Interviewer")]} notice="Transcription stopped working." />);
    expect(screen.getByText("hello")).toBeTruthy();
    expect(screen.getByText("Please repeat.")).toBeTruthy();
    expect(screen.getByRole("alert").textContent).toMatch(/stopped working/);
  });
});
