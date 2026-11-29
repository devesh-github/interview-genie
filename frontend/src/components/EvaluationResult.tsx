
import type { Evaluation } from "../services/api";

interface Props {
  evaluation: Evaluation;
}

function scoreClass(score: number): string {
  if (score >= 8) return "score-high";
  if (score >= 6) return "score-medium";
  return "score-low";
}

export default function EvaluationResult({
  evaluation,
}: Props) {
  const dimensions = [
    {
      label: "Technical accuracy",
      score: evaluation.technical_accuracy,
      weight: 40,
    },
    {
      label: "Depth",
      score: evaluation.depth,
      weight: 25,
    },
    {
      label: "Clarity",
      score: evaluation.clarity,
      weight: 15,
    },
    {
      label: "Practical application",
      score: evaluation.practical_application,
      weight: 20,
    },
  ];

  return (
    <section className="evaluation-result">
      <div className="evaluation-header">
        <div>
          <h4>AI Interview Evaluation</h4>
          <p className="muted">
            Rubric v{evaluation.rubric_version}
          </p>
        </div>

        <div
          className={`overall-score ${scoreClass(
            evaluation.overall_score
          )}`}
        >
          {evaluation.overall_score.toFixed(2)}
          <span> / 10</span>
        </div>
      </div>

      <div className="score-breakdown">
        {dimensions.map((dimension) => (
          <div
            className="score-dimension"
            key={dimension.label}
          >
            <div className="score-label">
              <span>
                {dimension.label}
                <small> ({dimension.weight}%)</small>
              </span>

              <strong>
                {dimension.score.toFixed(1)}/10
              </strong>
            </div>

            <div
              className="score-track"
              role="progressbar"
              aria-label={dimension.label}
              aria-valuenow={dimension.score}
              aria-valuemin={0}
              aria-valuemax={10}
            >
              <div
                className={`score-fill ${scoreClass(
                  dimension.score
                )}`}
                style={{
                  width: `${dimension.score * 10}%`,
                }}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="feedback-grid">
        <div className="feedback-strengths">
          <h4>Strengths</h4>

          {evaluation.strengths.length ? (
            <ul>
              {evaluation.strengths.map((item, index) => (
                <li key={index}>{item}</li>
              ))}
            </ul>
          ) : (
            <p>No specific strengths identified.</p>
          )}
        </div>

        <div className="feedback-improvements">
          <h4>Areas for improvement</h4>

          <ul>
            {evaluation.improvements.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </div>
      </div>

      <details className="model-answer">
        <summary>View suggested model answer</summary>

        <div className="model-answer-content">
          {evaluation.model_answer}
        </div>
      </details>

      <p className="evaluation-disclaimer">
        AI-generated feedback is for practice and
        may contain inaccuracies.
      </p>
    </section>
  );
}
