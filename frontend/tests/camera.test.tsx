import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { InterviewRoom } from "../src/components/InterviewRoom/InterviewRoom";
import { SelfView } from "../src/components/SelfView/SelfView";
import { AGENT_TIMEOUT_MS, JoinFlow, type Deps } from "../src/pages/joinMachine";
import { JoinPage } from "../src/pages/JoinPage";
import { api as realApi, ApiError } from "../src/services/api";
import { requestCamera } from "../src/services/camera";
import type { RoomHandlers } from "../src/services/room";
import { fakeCamera } from "./fakeCamera";

const NOTICE = "A camera is required. Your video is shown only to you. It is not stored, analysed or sent anywhere.";
const BLOCKED = "Camera access was blocked. Allow it in your browser's site settings, then retry.";
const MESSAGES = {
  NotAllowedError: BLOCKED,
  NotFoundError: "No camera was found. Connect one, then retry.",
  NotReadableError: "Your camera is being used by another application. Close it, then retry.",
  OverconstrainedError: "Your camera could not be started. Check it, then retry.",
};
const LOST = "Your camera stopped. Turn it back on to continue on video.";

const named = (name: string) => Object.assign(new Error(name), { name });

function setup(requestCameraStub: Deps["requestCamera"], over: Partial<Deps["api"]> = {}) {
  let handlers!: RoomHandlers;
  const api = {
    createSession: vi.fn(async () => ({ id: "s1" })),
    join: vi.fn(async () => ({ livekit_url: "ws://x", token: "t" })),
    getSession: vi.fn(async () => ({ status: "COMPLETED", end_reason: "all_questions_done" })),
    end: vi.fn(async () => {}),
    ...over,
  };
  const room = { connect: vi.fn(async () => {}), disconnect: vi.fn(async () => {}), startAudio: vi.fn(async () => {}), retrySpeech: vi.fn(async () => {}) };
  const flow = new JoinFlow({ api, requestMic: async () => {}, requestCamera: requestCameraStub, createRoom: (h) => ((handlers = h), room) });
  const start = () => flow.start({ profileId: "p", candidateRef: "c", consent: true });
  return { flow, api, start, h: () => handlers };
}

describe("camera required to join", () => {
  it.each(Object.entries(MESSAGES))("explains %s and calls no server", async (name, message) => {
    const { flow, api, start } = setup(async () => { throw named(name); });
    await start();
    expect(flow.state.screen).toBe("camera_unavailable");
    expect(flow.state.message).toBe(message);
    expect(api.createSession).not.toHaveBeenCalled();
    expect(api.join).not.toHaveBeenCalled();
  });

  it("joins when a retry succeeds", async () => {
    const camera = fakeCamera();
    let fail = true;
    const { flow, start } = setup(async () => { if (fail) throw named("NotFoundError"); return camera; });
    await start();
    fail = false;
    await flow.retry();
    expect(flow.state.screen).toBe("waiting_for_agent");
    expect(flow.state.camera).toBe(camera);
    await flow.leave();
  });
});

describe("camera during the interview", () => {
  it("warns when the camera stops, and clears the warning when it returns", async () => {
    const camera = fakeCamera();
    const { flow, start, h } = setup(async () => camera);
    await start();
    h().onAgentPresent();
    camera.change(true);
    expect(flow.state).toMatchObject({ screen: "live", cameraLost: true });
    camera.change(false);
    expect(flow.state.cameraLost).toBe(false);
  });

  it("asks for the camera again on restore, and says why if that fails", async () => {
    const first = fakeCamera();
    const second = fakeCamera();
    const answers = [async () => first, async () => { throw named("NotAllowedError"); }, async () => second];
    const { flow, start, h } = setup(() => answers.shift()!());
    await start();
    h().onAgentPresent();
    first.change(true);
    await flow.restoreCamera();
    expect(flow.state).toMatchObject({ screen: "live", cameraLost: true, cameraError: BLOCKED });
    await flow.restoreCamera();
    expect(flow.state).toMatchObject({ camera: second, cameraLost: false, cameraError: "" });
    expect(first.stop).toHaveBeenCalled();
    first.change(true); // the replaced camera no longer matters
    expect(flow.state.cameraLost).toBe(false);
  });
});

describe("camera release", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  async function released(finish: (s: ReturnType<typeof setup>) => Promise<unknown>, over: Partial<Deps["api"]> = {}) {
    const camera = fakeCamera();
    const s = setup(async () => camera, over);
    await s.start();
    await finish(s);
    expect(camera.stop).toHaveBeenCalled();
    expect(s.flow.state.camera).toBeNull();
    return s.flow.state.screen;
  }

  it("when the interview ends", async () => {
    expect(await released(async ({ h }) => { h().onDisconnected(); await vi.advanceTimersByTimeAsync(0); })).toBe("ended");
  });

  it("when the candidate leaves", async () => {
    expect(await released(({ flow }) => flow.leave())).toBe("ended");
  });

  it("when the interviewer never arrives", async () => {
    expect(await released(() => vi.advanceTimersByTimeAsync(AGENT_TIMEOUT_MS))).toBe("agent_unavailable");
  });

  it("when joining is refused", async () => {
    const join = vi.fn(async () => { throw new ApiError("session_ended", "This interview has already ended."); });
    expect(await released(async () => {}, { join })).toBe("refused");
  });

  it("releases a camera that arrives after the interview has ended", async () => {
    const first = fakeCamera();
    const late = fakeCamera();
    let deliver!: () => void;
    const answers = [Promise.resolve(first), new Promise<typeof late>((r) => (deliver = () => r(late)))];
    const { flow, start, h } = setup(() => answers.shift()!);
    await start();
    h().onAgentPresent();
    const restoring = flow.restoreCamera();
    await flow.leave();
    deliver();
    await restoring;
    expect(late.stop).toHaveBeenCalled();
    expect(flow.state.camera).toBeNull();
  });
});

describe("requestCamera", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("opens video only, reports loss and return, and stops every track", async () => {
    const track = { readyState: "live", muted: false, stop: vi.fn() } as unknown as MediaStreamTrack;
    const getUserMedia = vi.fn(async () => ({ getVideoTracks: () => [track], getTracks: () => [track] }));
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });
    const camera = await requestCamera();
    expect(getUserMedia).toHaveBeenCalledWith({ video: true, audio: false });
    const seen: boolean[] = [];
    camera.onChange((lost) => seen.push(lost));
    track.onmute!(new Event("mute"));
    track.onunmute!(new Event("unmute"));
    track.onended!(new Event("ended"));
    expect(seen).toEqual([true, false, true]);
    camera.stop();
    expect(track.stop).toHaveBeenCalled();
  });
});

describe("what the candidate sees", () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("states the camera rule before joining, and shows the reason when it fails", async () => {
    vi.spyOn(realApi, "profiles").mockResolvedValue([{ id: "p", name: "Java", role: "r", experience_years: 1, topics: [], duration_minutes: 10 }]);
    const getUserMedia = vi.fn(async (wanted: MediaStreamConstraints) => {
      if (wanted.video) throw named("NotAllowedError");
      return { getTracks: () => [] };
    });
    vi.stubGlobal("navigator", { mediaDevices: { getUserMedia } });
    render(<JoinPage />);
    expect(screen.getByText(NOTICE)).toBeTruthy();
    await screen.findByRole("option", { name: "Java" });
    fireEvent.change(screen.getByLabelText("Test identifier (not a real name)"), { target: { value: "t1" } });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Join Interview" }));
    expect(await screen.findByText(BLOCKED)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Retry" })).toBeTruthy();
  });

  it("shows the self-view labelled You, with a warning and restore button when lost", () => {
    const restore = vi.fn();
    const camera = fakeCamera();
    const view = render(<SelfView camera={camera} lost={false} error="" onRestore={restore} />);
    expect(screen.getByText("You")).toBeTruthy();
    expect((screen.getByLabelText("Your camera") as HTMLVideoElement).srcObject).toBe(camera.stream);
    expect(screen.queryByRole("alert")).toBeNull();
    view.rerender(<SelfView camera={camera} lost error="" onRestore={restore} />);
    expect(screen.getByRole("alert").textContent).toBe(LOST);
    fireEvent.click(screen.getByRole("button", { name: "Turn camera back on" }));
    expect(restore).toHaveBeenCalled();
  });

  it("puts the self-view in the room beside the interviewer", async () => {
    const { flow, start, h } = setup(async () => fakeCamera());
    await start();
    h().onAgentPresent();
    render(<InterviewRoom state={flow.state} onLeave={() => {}} onStartAudio={() => {}} onRetrySpeech={() => {}} onRestoreCamera={() => {}} />);
    expect(screen.getByText("AI interviewer")).toBeTruthy();
    expect(screen.getByText("You")).toBeTruthy();
  });
});
