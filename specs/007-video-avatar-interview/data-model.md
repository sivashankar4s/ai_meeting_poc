# Data Model: Video Interview with an Animated Interviewer

Nothing is stored. No database, API or report change. The following exists only in the page.

## JoinState (additions to the join flow state)

| Field | Type | Rules |
|---|---|---|
| screen | adds `camera_unavailable` | entered when the camera cannot be opened, before any server call |
| camera | camera handle or null | set only between a successful open and release |
| cameraLost | boolean | true while the open camera delivers no video |
| cameraError | string | why the last attempt to restore a lost camera failed; empty otherwise |
| voice | voice level source or null | null before the interviewer's audio arrives |
| avatarUnavailable | boolean | true when the audio cannot be analysed; never changes `screen` |

## CameraHandle

stream (local video only), `onChange(lost: boolean)`, `stop()` which ends every track.

## VoiceLevel

`level()` returns 0..1 for the current moment; `close()` releases the analyser.

## Mouth opening

A number 0..1 computed each frame from the level and the previous value. It is 0 when there is no
voice source, and returns to 0 within 0.2 s of silence.

## State changes

| From | To | Trigger |
|---|---|---|
| pre_join | camera_unavailable | camera cannot be opened |
| camera_unavailable | connecting | retry succeeds |
| any in-room screen | same screen, cameraLost=true | camera track ends or is muted |
| ended, refused, agent_unavailable | camera released | on entering the state |
