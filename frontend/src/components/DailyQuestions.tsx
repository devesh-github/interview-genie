import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";

import {
  api,
  getErrorMessage,
  type InterviewQuestion,
  type DailyProgress as DailyProgressData,
} from "../services/api";

import AnswerPanel from "./AnswerPanel";
import DailyProgress from "./DailyProgress";

import "./InterviewPractice.css";

export default function DailyQuestions({ onAnswerChange }: { onAnswerChange?: () => void }) {
  const [questions, setQuestions] =
    useState<InterviewQuestion[]>([]);

  const [progress, setProgress] =
    useState<DailyProgressData | null>(null);

  const [initializing, setInitializing] = useState(true);
  const [loading, setLoading] = useState(false);
  const [questionsLoaded, setQuestionsLoaded] = useState(false);
  const [error, setError] = useState("");
  const [progressError, setProgressError] = useState("");

  const generationLock = useRef(false);
  const progressRequest = useRef(0);

  const refreshProgress = useCallback(async () => {
    const requestId = ++progressRequest.current;

    try {
      const result = await api.getDailyProgress();

      if (requestId === progressRequest.current) {
        setProgress(result);
        setProgressError("");
      }
    } catch (err) {
      if (requestId === progressRequest.current) {
        setProgressError(getErrorMessage(err));
      }
    }
  }, []);

  const loadQuestions = useCallback(async () => {
    try {
      const result = await api.getTodayQuestions();

      setQuestions(result);
      setQuestionsLoaded(true);
    } catch (err) {
      setQuestionsLoaded(false);
      setError(getErrorMessage(err));
    } finally {
      setInitializing(false);
    }

    await refreshProgress();
  }, [refreshProgress]);

  useEffect(() => {
    void loadQuestions();
  }, [loadQuestions]);

  async function generate() {
    if (
      generationLock.current ||
      !questionsLoaded ||
      questions.length > 0
    ) {
      return;
    }

    generationLock.current = true;

    setLoading(true);
    setError("");

    try {
      const result = await api.generateQuestions();

      setQuestions(result);
      onAnswerChange?.();

      await refreshProgress();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);

      generationLock.current = false;
    }
  }

  return (
    <section className="panel daily-questions">
      <div className="questions-header">
        <div>
          <h2>Today's Interview Questions</h2>

          <p className="muted">
            Practice personalized interview questions
            and improve with AI-generated feedback.
          </p>
        </div>

        <button
          type="button"
          onClick={generate}
          disabled={
            initializing ||
            loading ||
            !questionsLoaded ||
            questions.length > 0
          }
        >
          {initializing
            ? "Loading..."
            : loading
              ? "Generating..."
              : questions.length > 0
                ? "Generated Today"
                : "Generate 5 Questions"}
        </button>
      </div>

      {error && (
        <div className="practice-error" role="alert">
          {error}
        </div>
      )}

      {!initializing && !questionsLoaded && (
        <button
          type="button"
          className="secondary-button"
          onClick={() => {
            setInitializing(true);
            setError("");
            void loadQuestions();
          }}
        >
          Reload questions
        </button>
      )}

      {progress && (
        <DailyProgress progress={progress} />
      )}

      {progressError && (
        <div className="practice-error" role="alert">
          <p>
            Progress could not be refreshed.
            Displayed values may be outdated.
          </p>

          <button
            type="button"
            className="secondary-button"
            onClick={refreshProgress}
          >
            Refresh progress
          </button>
        </div>
      )}

      {!initializing &&
        !loading &&
        questionsLoaded &&
        questions.length === 0 && (
          <div className="practice-empty">
            <h3>Ready for today's practice?</h3>

            <p>
              Generate your daily questions to get started.
            </p>
          </div>
        )}

      <div className="question-list">
        {questions.map((question) => (
          <article
            className="question-card"
            key={question.id}
          >
            <div className="question-meta">
              <span>Question {question.position}</span>
              <span>{question.skill}</span>

              <span
                className={question.difficulty.toLowerCase()}
              >
                {question.difficulty}
              </span>
            </div>

            <h3>{question.question_text}</h3>

            <AnswerPanel
              questionId={question.id}
              onAnswerChange={async () => {
                await refreshProgress();
                onAnswerChange?.();
              }}
            />
          </article>
        ))}
      </div>
    </section>
  );
}
