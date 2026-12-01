import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import PerformanceDashboard from "./components/PerformanceDashboard";
import LearningInsights from "./components/LearningInsights";
import DailyQuestions from "./components/DailyQuestions";

import {
  api,
  getErrorMessage,
  type ProfileInput,
  type Skill,
  type SkillInput,
} from "./services/api";

import "./App.css";

const emptyProfile: ProfileInput = {
  name: "",
  role: "",
  experience_years: 0,
  target_company: "",
};

const emptySkill: SkillInput = {
  name: "",
  level: "Intermediate",
  priority: "Medium",
};

function App() {
  const [profile, setProfile] =
    useState<ProfileInput>(emptyProfile);

  const [skills, setSkills] = useState<Skill[]>([]);

  const [skill, setSkill] =
    useState<SkillInput>(emptySkill);

  const [learningRevision, setLearningRevision] = useState(0);
  const [hasProfile, setHasProfile] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  // Load the existing profile and skills.
  useEffect(() => {
    async function load() {
      try {
        const saved = await api.getProfile();

        setProfile(saved);
        setHasProfile(true);

        const savedSkills = await api.getSkills();

        setSkills(savedSkills);
      } catch (error) {
        if (
          error instanceof Error &&
          !error.message.includes(
            "Create your profile first"
          )
        ) {
          setMessage(error.message);
        }
      }
    }

    void load();
  }, []);

  // Save or update the candidate profile.
  async function saveProfile(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    setBusy(true);
    setMessage("");

    try {
      const saved = await api.saveProfile(profile);

      setProfile(saved);
      setHasProfile(true);
      setMessage("Profile saved successfully");

      setSkills(await api.getSkills());
    } catch (error) {
      setMessage(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  // Add a new interview preparation skill.
  async function addSkill(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();

    if (!hasProfile) {
      setMessage("Save your profile before adding skills.");
      return;
    }

    setBusy(true);
    setMessage("");

    try {
      const created = await api.addSkill(skill);

      setSkills((current) => [
        ...current,
        created,
      ]);

      setSkill(emptySkill);
      setMessage("Skill added");
    } catch (error) {
      setMessage(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  // Remove an existing skill.
  async function deleteSkill(id: number) {
    setBusy(true);
    setMessage("");

    try {
      await api.deleteSkill(id);

      setSkills((current) =>
        current.filter((item) => item.id !== id)
      );

      setMessage("Skill deleted");
    } catch (error) {
      setMessage(getErrorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="app">
      {/* Application header */}

      <header className="header">
        <div className="brand">
          ✦ InterviewGenie
        </div>

        <span className="version">
          Sprint 5 · AI Interview Coach
        </span>
      </header>

      <main className="container">
        {/* Introduction */}

        <section className="intro">
          <span className="eyebrow">
            YOUR AI CAREER COACH
          </span>

          <h1>
            Prepare for your next big opportunity.
          </h1>

          <p>
            Personalize your interview preparation,
            practice daily questions and improve your
            answers with AI-powered feedback.
          </p>
        </section>

        {/* Global status message */}

        {message && (
          <div className="message" role="status">
            {message}
          </div>
        )}

        <div className="layout">
          {/* Candidate profile */}

          <section className="panel">
            <h2>Interview Profile</h2>

            <p className="muted">
              Tell us about your experience and target role.
            </p>

            <form onSubmit={saveProfile}>
              <label htmlFor="profile-name">
                Full name
              </label>

              <input
                id="profile-name"
                required
                value={profile.name}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    name: e.target.value,
                  })
                }
                placeholder="Your name"
              />

              <label htmlFor="profile-role">
                Target role
              </label>

              <input
                id="profile-role"
                required
                value={profile.role}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    role: e.target.value,
                  })
                }
                placeholder="Senior Software Engineer"
              />

              <label htmlFor="profile-experience">
                Years of experience
              </label>

              <input
                id="profile-experience"
                required
                type="number"
                min="0"
                max="60"
                value={profile.experience_years}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    experience_years: Number(
                      e.target.value
                    ),
                  })
                }
              />

              <label htmlFor="profile-company">
                Target company
              </label>

              <input
                id="profile-company"
                required
                value={profile.target_company}
                onChange={(e) =>
                  setProfile({
                    ...profile,
                    target_company: e.target.value,
                  })
                }
                placeholder="Google, Microsoft, Amazon..."
              />

              <button
                disabled={busy}
                type="submit"
              >
                Save Profile
              </button>
            </form>
          </section>

          {/* Skill management */}

          <section className="panel">
            <h2>My Skills</h2>

            <p className="muted">
              Choose the areas you want to practice.
            </p>

            <form onSubmit={addSkill}>
              <label htmlFor="skill-name">
                Skill name
              </label>

              <input
                id="skill-name"
                required
                value={skill.name}
                onChange={(e) =>
                  setSkill({
                    ...skill,
                    name: e.target.value,
                  })
                }
                placeholder="Python, Java, System Design..."
              />

              <label htmlFor="skill-level">
                Proficiency
              </label>

              <select
                id="skill-level"
                value={skill.level}
                onChange={(e) =>
                  setSkill({
                    ...skill,
                    level: e.target.value as SkillInput["level"],
                  })
                }
              >
                <option>Beginner</option>
                <option>Intermediate</option>
                <option>Advanced</option>
              </select>

              <label htmlFor="skill-priority">
                Interview priority
              </label>

              <select
                id="skill-priority"
                value={skill.priority}
                onChange={(e) =>
                  setSkill({
                    ...skill,
                    priority: e.target.value as SkillInput["priority"],
                  })
                }
              >
                <option>Low</option>
                <option>Medium</option>
                <option>High</option>
              </select>

              <button
                type="submit"
                disabled={busy || !hasProfile}
              >
                Add Skill
              </button>

              {!hasProfile && (
                <p className="muted">
                  Save your profile before adding skills.
                </p>
              )}
            </form>

            {/* Existing skills */}

            <div className="skills">
              {skills.map((item) => (
                <div
                  className="skill"
                  key={item.id}
                >
                  <div>
                    <strong>{item.name}</strong>

                    <small>
                      {item.level} · {item.priority} priority
                    </small>
                  </div>

                  <button
                    type="button"
                    className="delete"
                    disabled={busy}
                    onClick={() => deleteSkill(item.id)}
                  >
                    Remove
                  </button>
                </div>
              ))}
            </div>
          </section>
        </div>

        {/* Sprint 2 and Sprint 4 interview practice */}

        {hasProfile && (
          <>
            <PerformanceDashboard revision={learningRevision} />
            <LearningInsights skills={skills} revision={learningRevision} />
            <DailyQuestions onAnswerChange={() => setLearningRevision((n) => n + 1)} />
          </>
        )}
      </main>
    </div>
  );
}

export default App;
