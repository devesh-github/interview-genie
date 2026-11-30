import { useEffect, useState } from "react";
import { api, getErrorMessage, type LearningInsightsData, type Skill } from "../services/api";
import "./LearningInsights.css";

const score = (value: number | null) => value === null ? "Not assessed" : `${value.toFixed(1)}/10`;
const dimensions: Record<string, string> = {
  technical_accuracy: "Technical accuracy", depth: "Depth", clarity: "Clarity", practical_application: "Practical application",
};

export default function LearningInsights({ skills, revision }: { skills: Skill[]; revision: number }) {
  const [data, setData] = useState<LearningInsightsData | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const result = await api.getLearningInsights();
        if (active) setData(result);
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; };
  }, [skills, revision, refresh]);

  return (
    <section className="panel learning-insights" aria-labelledby="learning-heading">
      <div className="learning-header">
        <div><h2 id="learning-heading">Learning insights</h2><p className="muted">Personalized guidance from your recent evaluated practice.</p></div>
        <button type="button" disabled={loading} onClick={() => setRefresh(n => n + 1)}>Refresh insights</button>
      </div>
      {loading && <p role="status">Updating learning insights...</p>}
      {error && <p role="alert" className="learning-error">{error}{data ? " Displayed insights may be outdated." : ""}</p>}
      {data && <>
        <div className="learning-summary">
          <div><span>Weighted average</span><strong>{score(data.average_score)}</strong></div>
          <div><span>Evaluated questions</span><strong>{data.evaluated_questions}</strong></div>
          <div><span>Skills needing focus</span><strong>{data.focus_skills.length}</strong></div>
        </div>
        {data.skills.length === 0 && <p>Add a skill to receive personalized guidance.</p>}
        {data.focus_skills.length > 0 && <p><strong>Focus next:</strong> {data.focus_skills.join(", ")}</p>}
        <div className="learning-skills">
          {data.skills.map(skill => <article key={skill.skill} className="learning-skill">
            <h3>{skill.skill}</h3>
            <p className="muted">{skill.level} · {skill.priority} priority</p>
            <p><strong>{skill.mastery}</strong> · {score(skill.average_score)}</p>
            {skill.average_score !== null && <progress aria-label={`${skill.skill} weighted average`} max={10} value={skill.average_score} />}
            <p>{skill.evaluated_questions} distinct evaluated questions · Suggested difficulty: {skill.difficulty}</p>
            {Object.entries(skill.dimension_scores).map(([key, value]) => <div className="learning-dimension" key={key}>
              <span>{dimensions[key] ?? key}</span><span>{score(value)}</span>
              <progress aria-label={`${skill.skill} ${dimensions[key] ?? key}`} max={10} value={value} />
            </div>)}
            <p className="learning-recommendation">{skill.recommendation}</p>
          </article>)}
        </div>
        {data.practice_plan.length > 0 && <div className="learning-plan">
          <h3>Next practice plan</h3>
          <p className="muted">Preview for the next new question set. Today's saved questions will not change.</p>
          <ol>{data.practice_plan.map((slot, i) => <li key={i}><span>{slot.skill}</span><strong>{slot.difficulty}</strong></li>)}</ol>
        </div>}
        <p className="muted learning-note">Based on the last 90 days, with recent questions weighted more heavily. At least three distinct evaluated questions are needed for mastery classification. AI scores and mastery estimates are guidance, not formal assessments.</p>
      </>}
    </section>
  );
}
