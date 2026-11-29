
import type {
  DailyProgress as DailyProgressData,
} from "../services/api";

interface Props {
  progress: DailyProgressData;
}

export default function DailyProgress({
  progress,
}: Props) {
  const percentage = Math.max(
    0,
    Math.min(100, progress.completion_percentage)
  );

  return (
    <section className="daily-progress">
      <div className="progress-header">
        <div>
          <h3>Today's practice progress</h3>
          <p className="muted">
            Track your daily interview preparation.
          </p>
        </div>

        <strong className="progress-percentage">
          {percentage.toFixed(0)}%
        </strong>
      </div>

      <div
        className="progress-track"
        role="progressbar"
        aria-label="Daily practice completion"
        aria-valuenow={percentage}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className="progress-fill"
          style={{ width: `${percentage}%` }}
        />
      </div>

      <div className="progress-stats">
        <div className="progress-stat">
          <span>Answered</span>
          <strong>
            {progress.answered_questions}/
            {progress.total_questions}
          </strong>
        </div>

        <div className="progress-stat">
          <span>Evaluated</span>
          <strong>
            {progress.evaluated_questions}/
            {progress.total_questions}
          </strong>
        </div>

        <div className="progress-stat">
          <span>Remaining</span>
          <strong>
            {progress.remaining_questions}
          </strong>
        </div>

        <div className="progress-stat">
          <span>Average score</span>
          <strong>
            {progress.average_score === null
              ? "—"
              : `${progress.average_score.toFixed(2)}/10`}
          </strong>
        </div>
      </div>

      {progress.total_questions > 0 &&
        progress.answered_questions ===
          progress.total_questions && (
          <p className="practice-completed" role="status">
            All today's questions have been answered!
          </p>
        )}

      {progress.answered_questions >
        progress.evaluated_questions && (
        <p className="muted">
          Some answered questions still need an AI
          evaluation.
        </p>
      )}
    </section>
  );
}
