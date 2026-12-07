const API_URL = import.meta.env.DEV ? (import.meta.env.VITE_API_URL || "http://localhost:8000/api") : "/api";

export interface Profile {
  id: number;
  name: string;
  role: string;
  experience_years: number;
  target_company: string;
  created_at: string;
}

export type ProfileInput = Pick<
  Profile,
  "name" | "role" | "experience_years" | "target_company"
>;

export interface Skill {
  id: number;
  profile_id: number;
  name: string;
  level: "Beginner" | "Intermediate" | "Advanced";
  priority: "Low" | "Medium" | "High";
}

export type SkillInput = Pick<
  Skill,
  "name" | "level" | "priority"
>;

export interface InterviewQuestion {
  id: number;
  question_date: string;
  position: number;
  skill: string;
  difficulty: "Easy" | "Medium" | "Hard";
  question_text: string;
}

export interface Evaluation {
  id: number;
  answer_id: number;
  overall_score: number;
  technical_accuracy: number;
  depth: number;
  clarity: number;
  practical_application: number;
  strengths: string[];
  improvements: string[];
  model_answer: string;
  rubric_version: string;
  evaluated_at: string;
}

export interface InterviewAnswer {
  id: number;
  question_id: number;
  answer_text: string;
  created_at: string;
  evaluation: Evaluation | null;
}

export interface DailyProgress {
  total_questions: number;
  answered_questions: number;
  evaluated_questions: number;
  remaining_questions: number;
  completion_percentage: number;
  average_score: number | null;
}

interface ApiErrorDetail {
  code?: string;
  message?: string;
  answer_id?: number;
  answer_saved?: boolean;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code?: string;
  readonly answerId?: number;
  readonly answerSaved: boolean;

  constructor(
    message: string,
    status: number,
    detail?: ApiErrorDetail
  ) {
    super(message);

    this.name = "ApiError";
    this.status = status;
    this.code = detail?.code;
    this.answerId = detail?.answer_id;
    this.answerSaved = detail?.answer_saved === true;
  }
}

export function getErrorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "An unexpected error occurred.";
}

async function request<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  let response: Response;

  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "X-IG-CSRF": "1",
        ...options?.headers,
      },
    });
  } catch {
    throw new ApiError(
      "Unable to connect to the backend. Check that FastAPI is running.",
      0
    );
  }

  if (!response.ok) {
    if (response.status === 401 && !["/auth/login", "/auth/register", "/auth/me"].includes(path)) {
      window.dispatchEvent(new Event("ig-session-expired"));
    }
    const error = await response.json().catch(() => ({}));
    const detail = error.detail;

    if (typeof detail === "string") {
      throw new ApiError(detail, response.status);
    }

    if (
      detail &&
      typeof detail === "object" &&
      !Array.isArray(detail)
    ) {
      throw new ApiError(
        detail.message || `Request failed: ${response.status}`,
        response.status,
        detail
      );
    }

    if (Array.isArray(detail)) {
      const message = detail
        .map((item: { msg?: string }) =>
          item.msg || "Invalid input"
        )
        .join("; ");

      throw new ApiError(message, response.status);
    }

    throw new ApiError(
      `Request failed: ${response.status}`,
      response.status
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

export interface SkillInsight {
  skill: string;
  priority: string;
  level: string;
  evaluated_questions: number;
  average_score: number | null;
  mastery: string;
  dimension_scores: Record<string, number>;
  recommendation: string;
  difficulty: InterviewQuestion["difficulty"];
}

export interface LearningInsightsData {
  skills: SkillInsight[];
  evaluated_questions: number;
  average_score: number | null;
  focus_skills: string[];
  practice_plan: { skill: string; difficulty: InterviewQuestion["difficulty"] }[];
}

export interface DashboardData {
  days: number; generated: number; answered: number; evaluated: number;
  average_score: number | null; score_change: number | null; completion_rate: number;
  current_streak: number; longest_streak: number; readiness: number | null;
  trend: {day: string; generated: number; answered: number; evaluated: number; average_score: number | null}[];
  skills: {skill: string; evaluated: number; average_score: number}[];
}

export interface ScheduleInput { enabled: boolean; practice_time: string; timezone: string }
export interface ScheduleStatus extends ScheduleInput { local_date: string; due: boolean }
export interface MockSetup {
  role: string; kind: "Technical" | "Behavioral" | "Mixed";
  difficulty: "Easy" | "Medium" | "Hard" | "Adaptive";
  duration: 15 | 30 | 45;
}
export interface MockSession extends MockSetup {
  id: number; started_at: number; deadline: number; server_time: number;
  status: "active" | "finished" | "evaluated";
  questions: string[]; answers: Record<string, string>;
  report: null | { overall_score: number; answered_count: number; rubric_version: string;
    feedback: {position: number; score: number; feedback: string}[];
    strengths: string[]; improvements: string[] };
}
export const api = {
  listMocks: () => request<MockSession[]>("/mock-interviews"),
  getMock: (id: number) => request<MockSession>(`/mock-interviews/${id}`),
  startMock: (data: MockSetup & {request_id: string}) => request<MockSession>("/mock-interviews", {method:"POST", body:JSON.stringify(data)}),
  saveMock: (id: number, position: number, answer_text: string) => request<MockSession>(`/mock-interviews/${id}/answers/${position}`, {method:"PUT", body:JSON.stringify({answer_text})}),
  finishMock: (id: number) => request<MockSession>(`/mock-interviews/${id}/finish`, {method:"POST"}),
  evaluateMock: (id: number) => request<MockSession>(`/mock-interviews/${id}/evaluate`, {method:"POST"}),
  getSchedule: () => request<ScheduleStatus>("/schedule"),
  saveSchedule: (data: ScheduleInput) => request<ScheduleStatus>("/schedule", {method:"PUT",body:JSON.stringify(data)}),
  me: () => request<{id:number;email:string}>("/auth/me"),
  login: (email:string,password:string) => request<{id:number;email:string}>("/auth/login", {method:"POST",body:JSON.stringify({email,password})}),
  register: (email:string,password:string) => request<{id:number;email:string}>("/auth/register", {method:"POST",body:JSON.stringify({email,password})}),
  deleteAccount: (password: string) => request<{ok:boolean}>("/auth/account", {method:"DELETE",body:JSON.stringify({password})}),
  logout: () => request<{ok:boolean}>("/auth/logout", {method:"POST"}),
  getDashboard: (days: number) => request<DashboardData>(`/analytics/dashboard?days=${days}`),
  getLearningInsights: () => request<LearningInsightsData>("/learning/insights"),

  // Sprint 1: Profile

  getProfile: () =>
    request<Profile>("/profile"),

  saveProfile: (data: ProfileInput) =>
    request<Profile>("/profile", {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  // Sprint 1: Skills

  getSkills: () =>
    request<Skill[]>("/skills"),

  addSkill: (data: SkillInput) =>
    request<Skill>("/skills", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  deleteSkill: (id: number) =>
    request<void>(`/skills/${id}`, {
      method: "DELETE",
    }),

  // Sprint 2: Questions

  getTodayQuestions: () =>
    request<InterviewQuestion[]>("/questions/today"),

  generateQuestions: () =>
    request<InterviewQuestion[]>("/questions/generate", {
      method: "POST",
    }),

  // Sprint 3: Answers

  submitAnswer: (
    questionId: number,
    answerText: string
  ) =>
    request<InterviewAnswer>(
      `/questions/${questionId}/answers`,
      {
        method: "POST",
        body: JSON.stringify({
          answer_text: answerText,
        }),
      }
    ),

  getAnswers: (questionId: number) =>
    request<InterviewAnswer[]>(
      `/questions/${questionId}/answers`
    ),

  getAnswer: (answerId: number) =>
    request<InterviewAnswer>(
      `/answers/${answerId}`
    ),

  retryEvaluation: (answerId: number) =>
    request<InterviewAnswer>(
      `/answers/${answerId}/evaluate`,
      {
        method: "POST",
      }
    ),

  getDailyProgress: () =>
    request<DailyProgress>(
      "/questions/today/progress"
    ),
};
