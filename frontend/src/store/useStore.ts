/**
 * MentorApp Global State — Zustand store
 * Manages: user, active session, character state, focus monitor
 */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'

// ── Types ─────────────────────────────────────────────────────────────────
export interface UserState {
  id: string
  username: string
  level: number
  total_xp: number
  xp_to_next: number
  streak_days: number
  session_count: number
  learning_style: string
  current_focus: string
  character_stage: number
}

export interface SessionState {
  id: string | null
  project_id: string | null
  started_at: string | null
  is_active: boolean
  distraction_events: DistractionEvent[]
  consecutive_distractions: number
}

export interface DistractionEvent {
  at_minute: number
  event_type: string
  duration_sec: number
  recovered_sec: number
}

export interface AvatarReaction {
  animation: string
  severity: number
  message: string
  sound: string
  screen_effect?: string
}

export interface MentorMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
}

interface AppStore {
  // User
  user: UserState | null
  setUser: (user: UserState) => void
  updateXp: (xp: number, newLevel?: number) => void

  // Session
  session: SessionState
  startSession: (sessionId: string, projectId?: string) => void
  endSession: () => void
  addDistractionEvent: (event: DistractionEvent) => void
  resetDistractionStreak: () => void

  // Avatar / Character
  avatarReaction: AvatarReaction | null
  setAvatarReaction: (reaction: AvatarReaction | null) => void
  isScreenDarkened: boolean
  setScreenDarkened: (v: boolean) => void

  // Mentor
  mentorMode: 'explainer' | 'challenger' | 'co-builder'
  setMentorMode: (mode: 'explainer' | 'challenger' | 'co-builder') => void
  conversation: MentorMessage[]
  addMessage: (msg: MentorMessage) => void
  clearConversation: () => void

  // Focus monitor
  isFocusMonitorActive: boolean
  setFocusMonitorActive: (v: boolean) => void
  workspaceBoundary: { x: number; y: number; w: number; h: number } | null
  setWorkspaceBoundary: (b: { x: number; y: number; w: number; h: number }) => void

  // UI
  showXpToast: { xp: number; reason: string } | null
  setXpToast: (toast: { xp: number; reason: string } | null) => void
}

export const useStore = create<AppStore>()(
  persist(
    (set, get) => ({
      // ── User ──────────────────────────────────────────────────────────
      user: null,
      setUser: (user) => set({ user }),
      updateXp: (xp, newLevel) =>
        set((s) => ({
          user: s.user
            ? {
                ...s.user,
                total_xp: s.user.total_xp + xp,
                level: newLevel ?? s.user.level,
              }
            : null,
        })),

      // ── Session ────────────────────────────────────────────────────────
      session: {
        id: null,
        project_id: null,
        started_at: null,
        is_active: false,
        distraction_events: [],
        consecutive_distractions: 0,
      },
      startSession: (sessionId, projectId) =>
        set({
          session: {
            id: sessionId,
            project_id: projectId || null,
            started_at: new Date().toISOString(),
            is_active: true,
            distraction_events: [],
            consecutive_distractions: 0,
          },
        }),
      endSession: () =>
        set((s) => ({
          session: { ...s.session, is_active: false, id: null },
          isFocusMonitorActive: false,
          avatarReaction: null,
        })),
      addDistractionEvent: (event) =>
        set((s) => ({
          session: {
            ...s.session,
            distraction_events: [...s.session.distraction_events, event],
            consecutive_distractions: s.session.consecutive_distractions + 1,
          },
        })),
      resetDistractionStreak: () =>
        set((s) => ({
          session: { ...s.session, consecutive_distractions: 0 },
        })),

      // ── Avatar ─────────────────────────────────────────────────────────
      avatarReaction: null,
      setAvatarReaction: (reaction) => set({ avatarReaction: reaction }),
      isScreenDarkened: false,
      setScreenDarkened: (v) => set({ isScreenDarkened: v }),

      // ── Mentor ─────────────────────────────────────────────────────────
      mentorMode: 'co-builder',
      setMentorMode: (mode) => set({ mentorMode: mode }),
      conversation: [],
      addMessage: (msg) => set((s) => ({ conversation: [...s.conversation, msg] })),
      clearConversation: () => set({ conversation: [] }),

      // ── Focus monitor ──────────────────────────────────────────────────
      isFocusMonitorActive: false,
      setFocusMonitorActive: (v) => set({ isFocusMonitorActive: v }),
      workspaceBoundary: null,
      setWorkspaceBoundary: (b) => set({ workspaceBoundary: b }),

      // ── UI ─────────────────────────────────────────────────────────────
      showXpToast: null,
      setXpToast: (toast) => set({ showXpToast: toast }),
    }),
    {
      name: 'mentorapp-store',
      partialize: (state) => ({
        user: state.user,
        mentorMode: state.mentorMode,
      }),
    }
  )
)
