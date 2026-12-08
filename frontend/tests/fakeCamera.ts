import { vi } from "vitest";
import type { CameraHandle } from "../src/services/camera";

/** Stand-in camera; `change(true)` plays the part of a camera that stops. */
export function fakeCamera() {
  let listener: (lost: boolean) => void = () => {};
  return {
    stream: {} as MediaStream,
    onChange: (next: (lost: boolean) => void) => void (listener = next),
    stop: vi.fn(),
    change: (lost: boolean) => listener(lost),
  } satisfies CameraHandle & { change(lost: boolean): void };
}
