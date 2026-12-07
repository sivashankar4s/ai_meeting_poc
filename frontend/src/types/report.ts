export interface Capability {
  calls: number;
  unknown_cost_calls: number;
  units: Record<string, number>;
  avg_latency_ms: number | null;
  cost_usd: number | null;
}

export interface Evaluation {
  id: string;
  is_followup: boolean;
  source: "interview" | "typed";
  assessment: string;
  demonstrated_concepts: string[];
  missing_concepts: string[];
  rationale: string | null;
  answer_turn_ids: string[];
  model: string | null;
  error: string | null;
}

export interface Report {
  session: { id: string; candidate_ref: string; status: string; end_reason: string | null; duration_seconds: number | null; role: string };
  profile: { role: string; experience_years: number; topics: string[] };
  questions: {
    question_id: string;
    question: string;
    topic: string;
    status: string;
    answers: { turn_id: string; text: string }[];
    followups: { turn_id: string; text: string }[];
    evaluations: Evaluation[];
  }[];
  transcript: { sequence: number; speaker: string; kind: string; text: string }[];
  usage: {
    by_capability: Record<"STT" | "LLM" | "TTS", Capability>;
    total_cost_usd: number | null;
    cost_complete: boolean;
    pricing_as_of: string | null;
  };
  latency: { turns: number; p90_ms: number | null };
  failures: { capability: string; outcome: string; attempt: number }[];
  assumptions: string[];
  notice: string;
}
