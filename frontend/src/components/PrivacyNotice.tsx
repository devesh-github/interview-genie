export default function PrivacyNotice() {
  return <details style={{margin:"16px 0"}}>
    <summary>Privacy and AI data use</summary>
    <p>InterviewGenie stores your email, password hash, profile, skills, practice answers, interview reports and schedule to provide your account and learning history.</p>
    <p>When you request AI questions or feedback, relevant profile information, skills, questions and answers are sent to Google Gemini. Free-tier processing may include use for service improvement and human review, subject to Google's applicable terms. Do not enter confidential employer information or sensitive personal data.</p>
    <p>Public hosting is planned using Render and Neon. Security records and usage counters help prevent abuse. Account deletion removes active account data and sessions; limited abuse-prevention records and aggregate usage may remain. Provider records and backups are not immediately erased by this action.</p>
    <p>AI feedback may be inaccurate and is intended for practice, not employment decisions. See <a href="https://ai.google.dev/gemini-api/terms" target="_blank" rel="noreferrer">Google Gemini API terms</a>.</p>
  </details>;
}
