import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { JoinFlow, type Deps } from "../src/pages/joinMachine";
import type { RoomHandlers } from "../src/services/room";
import { ApiError } from "../src/services/api";
import { fakeCamera } from "./fakeCamera";

function setup(over: Partial<Deps["api"]> = {}, mic: () => Promise<void> = async () => {}) {
  let handlers!: RoomHandlers;
  const api = {
    createSession: vi.fn(async () => ({ id: "s1" })),
    join: vi.fn(async () => ({ livekit_url: "ws://x", token: "t" })),
    getSession: vi.fn(async () => ({ status: "FAILED", end_reason: "connection_lost" })),
    end: vi.fn(async () => {}),
    ...over,
  };
  const room = { connect: vi.fn(async () => {}), disconnect: vi.fn(async () => {}), startAudio: vi.fn(async () => {}), retrySpeech: vi.fn(async () => {}) };
  const flow = new JoinFlow({ api, requestMic: mic, requestCamera: async () => fakeCamera(), createRoom: (h) => ((handlers = h), room) });
  const start = () => flow.start({ profileId: "p", candidateRef: "c", consent: true });
  return { flow, api, room, start, h: () => handlers };
}

describe("JoinFlow", () => {
  beforeEach(() => vi.useFakeTimers());
  afterEach(() => vi.useRealTimers());

  it("starts in pre_join and requires consent", async () => {
    const { flow, api } = setup();
    expect(flow.state.screen).toBe("pre_join");
    await flow.start({ profileId: "p", candidateRef: "c", consent: false });
    expect(api.createSession).not.toHaveBeenCalled();
  });

  it("shows requesting_mic, then mic_denied without calling join, and can retry", async () => {
    let deny = true;
    const { flow, api, start } = setup({}, async () => { if (deny) throw new Error("NotAllowedError"); });
    const first = start();
    expect(flow.state.screen).toBe("requesting_mic");
    await first;
    expect(flow.state.screen).toBe("mic_denied");
    expect(api.join).not.toHaveBeenCalled();
    deny = false;
    await flow.retry();
    expect(flow.state.screen).toBe("waiting_for_agent");
  });

  it("goes connecting, waiting_for_agent, live, then notes the microphone", async () => {
    const { flow, start, h } = setup();
    const seen: string[] = [];
    flow.subscribe(() => seen.push(flow.state.screen));
    await start();
    expect(seen).toContain("connecting");
    expect(flow.state.screen).toBe("waiting_for_agent");
    h().onAgentPresent();
    expect(flow.state.screen).toBe("live");
    h().onEvent({ type: "mic_detected" });
    expect(flow.state.micDetected).toBe(true);
  });

  it("reports agent_unavailable after 20 seconds", async () => {
    const { flow, api, start } = setup();
    await start();
    await vi.advanceTimersByTimeAsync(19_999);
    expect(flow.state.screen).toBe("waiting_for_agent");
    await vi.advanceTimersByTimeAsync(1);
    expect(flow.state.screen).toBe("agent_unavailable");
    expect(api.end).toHaveBeenCalledWith("s1", "agent_unavailable");
  });

  it("shows reconnecting and returns to live", async () => {
    const { flow, start, h } = setup();
    await start();
    h().onAgentPresent();
    h().onReconnecting();
    expect(flow.state.screen).toBe("reconnecting");
    h().onReconnected();
    expect(flow.state.screen).toBe("live");
  });

  it("shows refused with the server message", async () => {
    const { flow, start } = setup({ join: vi.fn(async () => { throw new ApiError("session_ended", "This interview has already ended."); }) });
    await start();
    expect(flow.state.screen).toBe("refused");
    expect(flow.state.message).toBe("This interview has already ended.");
  });

  it("shows ended when the room closes, with the reason", async () => {
    const { flow, start, h } = setup();
    await start();
    h().onAgentPresent();
    h().onDisconnected();
    await vi.advanceTimersByTimeAsync(0);
    expect(flow.state.screen).toBe("ended");
    expect(flow.state.message).toMatch(/connection was lost/i);
  });

  it("ends the session when the candidate leaves", async () => {
    const { flow, api, room, start, h } = setup();
    await start();
    h().onAgentPresent();
    await flow.leave();
    expect(api.end).toHaveBeenCalledWith("s1", "candidate");
    expect(room.disconnect).toHaveBeenCalled();
    expect(flow.state.screen).toBe("ended");
  });
});
