import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import PrivacyNotice from "./components/PrivacyNotice";
import PerformanceDashboard from "./components/PerformanceDashboard";
import LearningInsights from "./components/LearningInsights";
import PracticeSchedule from "./components/PracticeSchedule";
import MockInterviews from "./components/MockInterviews";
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

function PracticeApp() {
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
          Sprint 8 · AI Interview Coach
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

        <PracticeSchedule />
        {/* Sprint 2 and Sprint 4 interview practice */}

        {hasProfile && (
          <>
            <MockInterviews role={profile.role} />
            <PerformanceDashboard revision={learningRevision} />
            <LearningInsights skills={skills} revision={learningRevision} />
            <DailyQuestions onAnswerChange={() => setLearningRevision((n) => n + 1)} />
          </>
        )}
      </main>
    </div>
  );
}

function App() {
  const [user, setUser] = useState<{id:number;email:string}|null>(null);
  const [loading, setLoading] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [register, setRegister] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  useEffect(() => {
    const expired = () => { setUser(null); setDeleting(false); setDeletePassword(""); setError("Session expired. Please sign in again."); };
    window.addEventListener("ig-session-expired", expired);
    return () => window.removeEventListener("ig-session-expired", expired);
  }, []);
  async function removeAccount(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setError("");
    try { await api.deleteAccount(deletePassword); setUser(null); setDeleting(false); setError("Account deleted."); }
    catch (e) { setError(getErrorMessage(e)); }
    finally { setDeletePassword(""); setBusy(false); }
  }
  useEffect(() => { api.me().then(setUser).catch(() => setUser(null)).finally(() => setLoading(false)); }, []);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setError("");
    try { setUser(await (register ? api.register(email,password) : api.login(email,password))); setPassword(""); }
    catch(e) { setError(getErrorMessage(e)); } finally { setBusy(false); }
  }
  async function logout() {
    setBusy(true); setError("");
    try { await api.logout(); setUser(null); setDeleting(false); setDeletePassword(""); } catch(e) { setError(getErrorMessage(e)); } finally { setBusy(false); }
  }
  if (loading) return <p>Checking session…</p>;
  if (user) return <><div style={{padding:16}}>{user.email} <button disabled={busy} onClick={() => void logout()}>Sign out</button> <button disabled={busy} onClick={() => {setDeleting(!deleting);setDeletePassword("");setError("");}}>Account settings</button>
    <PrivacyNotice />
    {deleting && <form onSubmit={removeAccount} style={{display:"grid",gap:12,maxWidth:420}}>
      <h2>Delete account</h2><p>This permanently removes your active account and practice history. You cannot recreate this email's account until tomorrow (UTC).</p>
      <label>Confirm password<input type="password" required minLength={12} maxLength={128} autoComplete="current-password" value={deletePassword} onChange={e=>setDeletePassword(e.target.value)}/></label>
      <label><input type="checkbox" required/> I understand that my account and practice history will be deleted.</label>
      <button type="submit" disabled={busy}>Permanently delete account</button>
      <button type="button" disabled={busy} onClick={()=>{setDeleting(false);setDeletePassword("");}}>Cancel</button>
    </form>}{error && <p role="alert">{error}</p>}</div><PracticeApp key={user.id}/></>;
  return <main style={{maxWidth:420,margin:"60px auto",padding:24}}><h1>InterviewGenie</h1><h2>{register ? "Create account" : "Sign in"}</h2><form onSubmit={submit} style={{display:"grid",gap:12}}><label>Email<input type="email" required value={email} onChange={e=>setEmail(e.target.value)} autoComplete="email"/></label><label>Password<input type="password" required minLength={12} maxLength={128} value={password} onChange={e=>setPassword(e.target.value)} autoComplete={register?"new-password":"current-password"}/></label><button disabled={busy}>{register?"Register":"Sign in"}</button></form><button disabled={busy} onClick={()=>{setRegister(!register);setError("");}}> {register?"Already registered? Sign in":"Create account"}</button>{error && <p role="alert">{error}</p>}<PrivacyNotice /></main>;
}
export default App;
