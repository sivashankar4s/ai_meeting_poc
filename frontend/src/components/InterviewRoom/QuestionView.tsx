import type { Question } from "../../types/session";

interface Props {
  question: Question;
  speechFailed: boolean;
  onRetry: () => void;
}

export function QuestionView({ question, speechFailed, onRetry }: Props) {
  return (
    <div className="question">
      <p className="progress">
        {`Question ${question.index} of ${question.total}${question.is_followup ? " · follow-up" : ""}`}
      </p>
      <p className="text">{question.text}</p>
      {speechFailed && (
        <>
          <p role="alert">The question could not be spoken. Please read it above.</p>
          <button type="button" onClick={onRetry}>Play again</button>
        </>
      )}
    </div>
  );
}
