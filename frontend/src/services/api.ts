/**
 * MentorApp API Service
 * Centralised axios client — all backend calls go through here.
 */

import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30_000,
  headers: { 'Content-Type': 'application/json' },
})

// ── Interceptors ─────────────────────────────────────────────────────────
api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const message = err.response?.data?.detail || err.message || 'Unknown error'
    console.error('[API Error]', message)
    return Promise.reject(new Error(message))
  }
)

// ── User ─────────────────────────────────────────────────────────────────
export const userApi = {
  create: (data: { username: string; email: string; learning_style: string; current_focus: string }) =>
    api.post('/users/', data),
  get: (userId: string) => api.get(`/users/${userId}`),
  stats: (userId: string) => api.get(`/users/${userId}/stats`),
}

// ── Skills ───────────────────────────────────────────────────────────────
export const skillsApi = {
  onboarding: (userId: string, domain: string, level: number) =>
    api.post('/skills/onboarding', { user_id: userId, domain, self_reported_level: level }),
  getGraph: (userId: string) => api.get(`/skills/${userId}`),
  addSkill: (userId: string, name: string, domain: string, level: number) =>
    api.post('/skills/', { user_id: userId, name, domain, level }),
  addGaps: (skillNodeId: string, gaps: string[]) =>
    api.post('/skills/gaps', { skill_node_id: skillNodeId, gaps }),
}

// ── Projects ─────────────────────────────────────────────────────────────
export const projectsApi = {
  generate: (userId: string) => api.post('/projects/generate', { user_id: userId }),
  create: (data: object) => api.post('/projects/', data),
  complete: (projectId: string, repoUrl?: string, demoUrl?: string) =>
    api.post(`/projects/${projectId}/complete`, { project_id: projectId, repo_url: repoUrl, demo_url: demoUrl }),
  history: (userId: string) => api.get(`/projects/${userId}/history`),
}

// ── Mentor ───────────────────────────────────────────────────────────────
export const mentorApi = {
  chat: (data: {
    user_id: string
    session_id?: string
    project_id?: string
    mode: string
    conversation_history: Array<{ role: string; content: string }>
    message: string
  }) => api.post('/mentor/chat', data),
  modes: () => api.get('/mentor/modes'),
}

// ── Sessions ─────────────────────────────────────────────────────────────
export const sessionsApi = {
  start: (userId: string, projectId?: string) =>
    api.post('/sessions/start', { user_id: userId, project_id: projectId }),
  end: (sessionId: string, events: object[], reflection?: string) =>
    api.post('/sessions/end', {
      session_id: sessionId,
      distraction_events: events,
      reflection_text: reflection,
    }),
  reportDistraction: (sessionId: string, eventType: string, durationSec: number, consecutive: number) =>
    api.post('/sessions/distraction', {
      session_id: sessionId,
      event_type: eventType,
      duration_sec: durationSec,
      consecutive_count: consecutive,
    }),
  history: (userId: string) => api.get(`/sessions/${userId}`),
}

// ── Quiz ─────────────────────────────────────────────────────────────────
export const quizApi = {
  generate: (userId: string, sourceText: string, skillName: string, sessionId?: string, count = 5) =>
    api.post('/quiz/generate', {
      user_id: userId,
      source_text: sourceText,
      skill_name: skillName,
      session_id: sessionId,
      count,
    }),
  answer: (questionId: string, userAnswer: string, timeTakenS: number, sessionId?: string) =>
    api.post('/quiz/answer', {
      question_id: questionId,
      user_answer: userAnswer,
      time_taken_s: timeTakenS,
      session_id: sessionId,
    }),
  due: (userId: string) => api.get(`/quiz/due/${userId}`),
}

// ── Character ─────────────────────────────────────────────────────────────
export const characterApi = {
  get: (userId: string) => api.get(`/character/${userId}`),
  react: (userId: string, consecutive: number, eventType: string) =>
    api.post(`/character/${userId}/react?consecutive=${consecutive}&event_type=${eventType}`),
}

// ── Gamification ─────────────────────────────────────────────────────────
export const gamificationApi = {
  allBadges: () => api.get('/gamification/badges'),
  userBadges: (userId: string) => api.get(`/gamification/${userId}/badges`),
  leaderboardStats: (userId: string) => api.get(`/gamification/${userId}/leaderboard-stats`),
}

export default api
