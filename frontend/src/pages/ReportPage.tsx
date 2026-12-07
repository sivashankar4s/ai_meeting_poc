import { useEffect, useState } from "react";
import { api } from "../services/api";
import type { Capability, Evaluation, Report } from "../types/report";

const NAMES = { STT: "Speech-to-text", LLM: "LLM", TTS: "Text-to-speech" } as const;

const label = (value: string) => value.charAt(0) + value.slice(1).toLowerCase().replaceAll("_", " ");
const money = (value: number | null) => (value === null ? "unknown" : `$${value.toFixed(4)}`);

/** A partly unknown cost is a lower bound, and must read as one. */
const costText = (value: number | null, complete: boolean) =>
  value === null || complete ? money(value) : `at least ${money(value)}`;

function unitText(units: Record<string, number>) {
  return (
    Object.entries(units)
      .filter(([, v]) => v > 0)
      .map(([k, v]) => `${Math.round(v).toLocaleString("en-US")} ${k.replaceAll("_", " ")}`)
      .join(", ") || "–"
  );
}

function EvaluationView({ e }: { e: Evaluation }) {
  return (
    <div className="evaluation">
      <p>
        <strong>{label(e.assessment)}</strong>
        {e.is_followup && " (follow-up)"}
        {e.source === "typed" && " (typed test, not from the interview)"}
        {e.error && ` · ${e.error}`}
      </p>
      {e.rationale && <p>{e.rationale}</p>}
      {e.demonstrated_concepts.length > 0 && <p>Demonstrated: {e.demonstrated_concepts.join("; ")}</p>}
      {e.missing_concepts.length > 0 && <p>Missing: {e.missing_concepts.join("; ")}</p>}
    </div>
  );
}

function CostRow({ name, c }: { name: string; c: Capability }) {
  return (
    <tr>
      <th scope="row">{name}</th>
      <td>{c.calls}</td>
      <td>{unitText(c.units)}</td>
      <td>{c.avg_latency_ms === null ? "–" : `${c.avg_latency_ms} ms`}</td>
      <td>{costText(c.cost_usd, c.unknown_cost_calls === 0)}</td>
    </tr>
  );
}

interface Props {
  sessionId: string;
  load?: (id: string) => Promise<Report>;
}

export function ReportPage({ sessionId, load = api.report }: Props) {
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    load(sessionId).then(setReport, (e: Error) => setError(e.message));
  }, [sessionId]); // eslint-disable-line react-hooks/exhaustive-deps

  if (error) return <p role="alert">{error}</p>;
  if (!report) return <p role="status">Loading report…</p>;

  const { session, usage, latency } = report;
  const seconds = session.duration_seconds;
  return (
    <article className="report">
      <p className="notice">{report.notice}</p>
      <h2>{`${session.role}, ${report.profile.experience_years} years`}</h2>
      <p>
        Candidate {session.candidate_ref} · {label(session.status)}
        {session.end_reason && ` (${label(session.end_reason).toLowerCase()})`}
        {seconds !== null && ` · ${Math.floor(seconds / 60)}m ${seconds % 60}s`}
      </p>
      <p className="muted">Session {session.id}</p>

      <h2>Questions</h2>
      {report.questions.map((q, i) => (
        <div key={q.question_id}>
          <h3>{`${i + 1}. ${q.question}`}</h3>
          <p className="muted">
            {q.topic} · <span>{label(q.status)}</span>
          </p>
          {q.followups.map((f) => <p key={f.turn_id}>Follow-up asked: {f.text}</p>)}
          {q.answers.map((a) => <blockquote key={a.turn_id}>{a.text}</blockquote>)}
          {q.evaluations.map((e) => <EvaluationView key={e.id} e={e} />)}
        </div>
      ))}

      <h2>Cost and usage</h2>
      <div className="scroll">
        <table>
          <thead>
            <tr><th>Capability</th><th>Calls</th><th>Usage</th><th>Avg latency</th><th>Estimated cost</th></tr>
          </thead>
          <tbody>
            {(["STT", "LLM", "TTS"] as const).map((k) => <CostRow key={k} name={NAMES[k]} c={usage.by_capability[k]} />)}
            <tr>
              <th scope="row">Total</th>
              <td />
              <td />
              <td />
              <td>{costText(usage.total_cost_usd, usage.cost_complete)}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="muted">Prices as of {usage.pricing_as_of ?? "unknown"}.</p>
      <p>
        {latency.p90_ms === null
          ? "Response delay: not measured."
          : `Response delay (90th percentile): ${latency.p90_ms} ms over ${latency.turns} turns.`}
        {report.failures.length > 0 && ` Failed provider calls: ${report.failures.length}.`}
      </p>
      <ul>{report.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>

      <h2>Transcript</h2>
      <ol>
        {report.transcript.map((t) => (
          <li key={t.sequence}>
            <strong>{t.speaker === "CANDIDATE" ? "Candidate" : "Interviewer"}: </strong>
            {t.text}
          </li>
        ))}
      </ol>
    </article>
  );
}
