export interface Profile {
  id: string;
  name: string;
  role: string;
  experience_years: number;
  topics: string[];
  duration_minutes: number;
}

export type SessionStatus =
  | "CREATED" | "JOINED" | "IN_PROGRESS" | "COMPLETED" | "ENDED_BY_CANDIDATE" | "FAILED";

export type EndReason = "candidate" | "agent_unavailable";

export interface Question {
  question_id: string;
  text: string;
  is_followup: boolean;
  index: number;
  total: number;
}

export type RoomEvent_ =
  | ({ type: "question" } & Question)
  | { type: "tts_failed"; text: string }
  | { type: "state"; status: SessionStatus }
  | { type: "mic_detected" }
  | { type: "repeat_request"; text: string }
  | { type: "error"; code: string };
