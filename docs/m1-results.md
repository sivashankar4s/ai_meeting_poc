# M1 Results: Join a Live Interview Room (2026-12-04)

Environment: one Windows 11 machine, native livekit-server 1.13.11, PostgreSQL 16, headless Chrome.

| Quickstart check | Result | How |
|---|---|---|
| Join, greeting, mic detected | Pass | Headless Chrome with a recorded clip as microphone: live and detected in 1.8 s |
| Greeting audible | Pass (signal only) | Audio signal measured in browser and scripted client; later confirmed by ear |
| Leave | Pass | Browser: ENDED_BY_CANDIDATE |
| Denied microphone | Pass | Browser: error and retry shown, no session created. Retry covered by unit test |
| No consent | Pass | Contract test |
| Refused (ended or unknown) | Pass | Contract and screen-state tests |
| No agent | Pass | Browser: FAILED `agent_unavailable` (24 s including page load) |
| Long drop | Pass | Scripted client disconnect: JOINED at 30 s, FAILED `connection_lost` at 60 s |
| Short drop and reconnect banner | **Not tested end to end** | Unit tests only; needs a real network interruption (second device) |
| Secrets | Pass | No API secret in API responses or built frontend |
| Time to greeting under 1 minute | Pass | Under 2 s once servers are running |

Automated: 17 backend tests, 8 frontend tests.

## Observations
- Chrome's default fake microphone (short beeps) does not trigger mic detection; speech does.
  Detection needs about 100 ms of continuous loud audio; check with real, quiet microphones.
- The agent logged a 128 ms event-loop stall while creating an SSL context. Watch this for turn latency in 002 and 003.
- The frontend bundle is about 790 kB (219 kB gzipped).

## Confirmed by a person (2026-12-04)
- Joined from a real browser: welcome voice heard and microphone access working.

## Still to do by a person
- Interrupt the network from a second device or similar.
