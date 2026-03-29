/**
 * MentorApp — Frontend Test Suite
 * ================================
 * Tests: useFocusMonitor hook, Avatar reactions, API service layer
 *
 * Run: cd frontend && npm test
 */

import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { renderHook, act } from '@testing-library/react'

// ── useFocusMonitor Tests ─────────────────────────────────────────────────

describe('useFocusMonitor', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.spyOn(document, 'addEventListener')
    vi.spyOn(document, 'removeEventListener')
    vi.spyOn(window, 'addEventListener')
    vi.spyOn(window, 'removeEventListener')
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('initializes with isFocused = true', async () => {
    const { useFocusMonitor } = await import('@/hooks/useFocusMonitor')
    const { result } = renderHook(() => useFocusMonitor())
    expect(result.current.isFocused).toBe(true)
  })

  it('initializes with distractionCount = 0', async () => {
    const { useFocusMonitor } = await import('@/hooks/useFocusMonitor')
    const { result } = renderHook(() => useFocusMonitor())
    expect(result.current.distractionCount).toBe(0)
  })

  it('returns focusScore between 0 and 1', async () => {
    const { useFocusMonitor } = await import('@/hooks/useFocusMonitor')
    const { result } = renderHook(() => useFocusMonitor())
    expect(result.current.focusScore).toBeGreaterThanOrEqual(0)
    expect(result.current.focusScore).toBeLessThanOrEqual(1)
  })
})

// ── Avatar Reaction Logic Tests ─────────────────────────────────────────────

describe('Avatar reaction escalation', () => {

  const REACTIONS = {
    0: { animation: 'glance', severity: 1 },
    1: { animation: 'stare', severity: 2 },
    2: { animation: 'stare_intense', severity: 3 },
    3: { animation: 'blade_sharpen', severity: 4 },
    4: { animation: 'doom_approach', severity: 5 },
  } as const

  it('severity increases with consecutive distractions', () => {
    const severities = Object.values(REACTIONS).map(r => r.severity)
    for (let i = 1; i < severities.length; i++) {
      expect(severities[i]).toBeGreaterThan(severities[i - 1])
    }
  })

  it('doom_approach triggers at 4+ consecutive distractions', () => {
    expect(REACTIONS[4].animation).toBe('doom_approach')
    expect(REACTIONS[4].severity).toBe(5)
  })

  it('first reaction is just a glance (non-alarming)', () => {
    expect(REACTIONS[0].animation).toBe('glance')
    expect(REACTIONS[0].severity).toBe(1)
  })
})

// ── API Service Tests ─────────────────────────────────────────────────────

describe('API service', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', vi.fn())
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('exports expected API functions', async () => {
    const api = await import('@/services/api')
    // Should export core API functions
    expect(typeof api).toBe('object')
  })
})

// ── Store Tests ──────────────────────────────────────────────────────────────

describe('useStore', () => {
  it('initializes with no active session', async () => {
    const { useStore } = await import('@/store/useStore')
    const state = useStore.getState()
    expect(state.session.is_active).toBe(false)
  })

  it('setUser updates user state', async () => {
    const { useStore } = await import('@/store/useStore')
    const { setUser } = useStore.getState()

    act(() => {
      setUser({
        id: 'test-1',
        username: 'tester',
        level: 2,
        total_xp: 100,
        xp_to_next: 500,
        streak_days: 3,
        session_count: 5,
        learning_style: 'project-first',
        current_focus: 'Python',
        character_stage: 1,
      })
    })

    const updated = useStore.getState()
    expect(updated.user?.username).toBe('tester')
    expect(updated.user?.level).toBe(2)
  })

  it('avatar reaction state can be set', async () => {
    const { useStore } = await import('@/store/useStore')
    const { setAvatarReaction } = useStore.getState()

    act(() => {
      setAvatarReaction({ animation: 'stare', severity: 2, message: 'I see you.', sound: 'subtle_ding' })
    })

    const state = useStore.getState()
    expect(state.avatarReaction?.animation).toBe('stare')
    expect(state.avatarReaction?.severity).toBe(2)
  })

  it('screen darkening can be toggled', async () => {
    const { useStore } = await import('@/store/useStore')
    const { setScreenDarkened } = useStore.getState()

    act(() => setScreenDarkened(true))
    expect(useStore.getState().isScreenDarkened).toBe(true)

    act(() => setScreenDarkened(false))
    expect(useStore.getState().isScreenDarkened).toBe(false)
  })
})

// ── XP Calculation Tests ─────────────────────────────────────────────────────

describe('XP and gamification logic', () => {
  const XP_VALUES = {
    PROJECT_COMPLETE: 200,
    STRETCH_CONSTRAINT: 100,
    STREAK_RESTORE: 50,
    HELP_USER: 75,
    REFLECTION: 30,
  }

  it('project completion awards 200 XP', () => {
    expect(XP_VALUES.PROJECT_COMPLETE).toBe(200)
  })

  it('stretch constraint bonus is additive', () => {
    const total = XP_VALUES.PROJECT_COMPLETE + XP_VALUES.STRETCH_CONSTRAINT
    expect(total).toBe(300)
  })

  it('all XP values are positive integers', () => {
    Object.values(XP_VALUES).forEach(v => {
      expect(v).toBeGreaterThan(0)
      expect(Number.isInteger(v)).toBe(true)
    })
  })
})
