
import { useEffect, useState } from "react";
import {
  api,
  type InterviewQuestion,
} from "../services/api";

export default function DailyQuestions() {
  const [questions, setQuestions] =
    useState<InterviewQuestion[]>([]);

  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    api.getTodayQuestions()
      .then(setQuestions)
      .catch(() =>
        setError("Unable to load today's questions.")
      )
      .finally(() => setInitializing(false));
  }, []);

  async function generate() {
    setLoading(true);
    setError("");

    try {
      const result = await api.generateQuestions();
      setQuestions(result);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Question generation failed."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="panel daily-questions">
      <div className="questions-header">
        <div>
          <h2>Today's Interview Questions</h2>
          <p>
            Five personalized questions for your
            interview preparation.
          </p>
        </div>

        <button
          onClick={generate}
          disabled={
            initializing ||
            loading ||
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
        <p className="error-message" role="alert">
          {error}
        </p>
      )}

      {!initializing &&
        !loading &&
        questions.length === 0 && (
          <p>No questions generated yet today.</p>
        )}

      <div className="question-list">
        {questions.map((q) => (
          <article className="question-card" key={q.id}>
            <div className="question-meta">
              <span>Question {q.position}</span>
              <span>{q.skill}</span>
              <span
                className={q.difficulty.toLowerCase()}
              >
                {q.difficulty}
              </span>
            </div>

            <h3>{q.question_text}</h3>
          </article>
        ))}
      </div>
    </section>
  );
}
