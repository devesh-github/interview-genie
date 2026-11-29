
import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";

import {
  api,
  ApiError,
  getErrorMessage,
  type InterviewAnswer,
} from "../services/api";

import EvaluationResult from "./EvaluationResult";

interface Props {
  questionId: number;
  onAnswerChange: () => Promise<void>;
}

const MAX_ANSWER_LENGTH = 6000;

export default function AnswerPanel({
  questionId,
  onAnswerChange,
}: Props) {
  const [answerText, setAnswerText] = useState("");
  const [history, setHistory] = useState<InterviewAnswer[]>([]);
  const [selectedId, setSelectedId] =
    useState<number | null>(null);

  const [initializing, setInitializing] = useState(true);
  const [historyLoaded, setHistoryLoaded] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [pendingAnswerId, setPendingAnswerId] =
    useState<number | null>(null);

  const requestLock = useRef(false);

  const selectedAnswer =
    history.find((item) => item.id === selectedId) ?? null;

  useEffect(() => {
    let active = true;

    api.getAnswers(questionId)
      .then((result) => {
        if (!active) return;

        setHistory(result);
        setHistoryLoaded(true);

        if (result.length > 0) {
          setSelectedId(result[0].id);
          setAnswerText(result[0].answer_text);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(getErrorMessage(err));
        }
      })
      .finally(() => {
        if (active) {
          setInitializing(false);
        }
      });

    return () => {
      active = false;
    };
  }, [questionId]);

  function rememberAnswer(answer: InterviewAnswer) {
    setHistory((current) =>
      [answer, ...current.filter(
        (item) => item.id !== answer.id
      )].sort((a, b) => b.id - a.id)
    );

    setSelectedId(answer.id);
    setAnswerText(answer.answer_text);
  }

  async function restoreHistory() {
    setInitializing(true);
    setError("");

    try {
      const result = await api.getAnswers(questionId);

      setHistory(result);
      setHistoryLoaded(true);

      if (result.length) {
        setSelectedId(result[0].id);
        setAnswerText(result[0].answer_text);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setInitializing(false);
    }
  }

  async function handleEvaluationError(err: unknown) {
    setError(getErrorMessage(err));

    if (
      err instanceof ApiError &&
      err.answerSaved &&
      err.answerId != null
    ) {
      const answerId = err.answerId;

      setPendingAnswerId(answerId);

      setNotice(
        "Your answer has been saved. You can retry evaluation later."
      );

      try {
        const saved = await api.getAnswer(answerId);

        rememberAnswer(saved);
      } catch {
        // The answer ID is retained even if
        // retrieving the saved answer fails.
      }
    } else {
      setNotice(
        "The request could not be confirmed. Check answer history before submitting again."
      );

      try {
        const updated = await api.getAnswers(questionId);
        setHistory(updated);

        const matching = updated.find(
          (item) => item.answer_text === answerText.trim()
        );

        if (matching) {
          rememberAnswer(matching);
        }
      } catch {
        // Preserve the current draft if offline.
      }
    }
  }

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    const normalized = answerText.trim();

    if (
      requestLock.current ||
      !historyLoaded ||
      !normalized ||
      normalized.length > MAX_ANSWER_LENGTH
    ) {
      return;
    }

    requestLock.current = true;

    setBusy(true);
    setError("");
    setNotice("");
    setPendingAnswerId(null);

    try {
      const result = await api.submitAnswer(
        questionId,
        normalized
      );

      rememberAnswer(result);

      setNotice("Answer evaluated successfully.");
    } catch (err) {
      await handleEvaluationError(err);
    } finally {
      await onAnswerChange();

      setBusy(false);
      requestLock.current = false;
    }
  }

  async function retry(answerId: number) {
    if (requestLock.current) return;

    requestLock.current = true;

    setBusy(true);
    setError("");
    setNotice("");

    try {
      const result = await api.retryEvaluation(answerId);

      rememberAnswer(result);
      setPendingAnswerId(null);

      setNotice("Evaluation completed successfully.");
    } catch (err) {
      await handleEvaluationError(err);
    } finally {
      await onAnswerChange();

      setBusy(false);
      requestLock.current = false;
    }
  }

  function selectAttempt(id: number) {
    const answer = history.find(
      (item) => item.id === id
    );

    if (!answer) return;

    setSelectedId(id);
    setAnswerText(answer.answer_text);
    setPendingAnswerId(null);
    setError("");
    setNotice("");
  }

  function newAttempt() {
    setSelectedId(null);
    setAnswerText("");
    setPendingAnswerId(null);
    setError("");
    setNotice("");
  }

  if (initializing) {
    return (
      <p className="muted" role="status">
        Loading answer history...
      </p>
    );
  }

  if (!historyLoaded) {
    return (
      <div className="answer-panel">
        <p className="error-message" role="alert">
          {error || "Answer history could not be loaded."}
        </p>

        <button
          type="button"
          onClick={restoreHistory}
        >
          Reload answer history
        </button>
      </div>
    );
  }

  const retryId =
    pendingAnswerId ??
    (
      selectedAnswer && !selectedAnswer.evaluation
        ? selectedAnswer.id
        : null
    );

  const unchanged =
    selectedAnswer !== null &&
    selectedAnswer.answer_text === answerText.trim();

  return (
    <div className="answer-panel">
      {history.length > 0 && (
        <div className="attempt-toolbar">
          <div>
            <label htmlFor={`attempt-${questionId}`}>
              Answer history ({history.length})
            </label>

            <select
              id={`attempt-${questionId}`}
              value={selectedId ?? ""}
              disabled={busy}
              onChange={(e) =>
                selectAttempt(Number(e.target.value))
              }
            >
              <option value="" disabled>
                New answer
              </option>

              {history.map((item, index) => (
                <option key={item.id} value={item.id}>
                  Attempt {history.length - index}
                  {" · "}
                  {item.evaluation
                    ? `${item.evaluation.overall_score.toFixed(2)}/10`
                    : "Evaluation pending"}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            className="secondary-button"
            disabled={busy}
            onClick={newAttempt}
          >
            New attempt
          </button>
        </div>
      )}

      <form className="answer-form" onSubmit={submit}>
        <label htmlFor={`answer-${questionId}`}>
          Your answer
        </label>

        <textarea
          id={`answer-${questionId}`}
          rows={6}
          maxLength={MAX_ANSWER_LENGTH}
          value={answerText}
          disabled={busy}
          required
          onChange={(e) => setAnswerText(e.target.value)}
          placeholder="Explain your answer as you would in a real interview..."
        />

        <div className="answer-footer">
          <span className="character-count">
            {answerText.length}/{MAX_ANSWER_LENGTH}
          </span>

          <button
            type="submit"
            disabled={
              busy ||
              !answerText.trim() ||
              (unchanged && !!selectedAnswer?.evaluation) ||
              (unchanged && retryId !== null)
            }
          >
            {busy
              ? "Evaluating..."
              : unchanged && selectedAnswer?.evaluation
                ? "Already evaluated"
                : "Submit & evaluate"}
          </button>
        </div>
      </form>

      {busy && (
        <p className="muted" role="status">
          Evaluating your answer. Please wait without
          submitting again.
        </p>
      )}

      {error && (
        <div className="practice-error" role="alert">
          {error}
        </div>
      )}

      {notice && (
        <div className="practice-notice" role="status">
          {notice}
        </div>
      )}

      {retryId !== null && (
        <div className="retry-panel">
          <p>
            This answer is saved, but its AI evaluation
            is not complete.
          </p>

          <button
            type="button"
            disabled={busy}
            onClick={() => retry(retryId)}
          >
            {busy ? "Please wait..." : "Retry saved evaluation"}
          </button>
        </div>
      )}

      {selectedAnswer?.evaluation && (
        <>
          {!unchanged && (
            <p className="muted">
              The evaluation below applies to the
              selected saved answer, not your edited draft.
            </p>
          )}

          <EvaluationResult
            evaluation={selectedAnswer.evaluation}
          />
        </>
      )}
    </div>
  );
}
