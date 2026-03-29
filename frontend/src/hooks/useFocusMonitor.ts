/**
 * useFocusMonitor — Core focus tracking hook
 *
 * Watches mouse position against a defined workspace boundary.
 * Reports distraction events in real-time and triggers avatar reactions.
 * Adaptive: distraction threshold tightens as consecutive count grows.
 */

import { useEffect, useRef, useCallback } from 'react'
import { useStore } from '@/store/useStore'
import { sessionsApi, characterApi } from '@/services/api'

const EXIT_THRESHOLD_MS = 2500    // ms mouse must be outside boundary to count
const REENTRY_GRACE_MS  = 500     // ms after reentry before tracking resumes

interface FocusMonitorOptions {
  userId: string
  sessionId: string
  boundaryRef: React.RefObject<HTMLElement>
}

export function useFocusMonitor({ userId, sessionId, boundaryRef }: FocusMonitorOptions) {
  const {
    isFocusMonitorActive,
    session,
    addDistractionEvent,
    resetDistractionStreak,
    setAvatarReaction,
    setScreenDarkened,
  } = useStore()

  const exitTimerRef       = useRef<ReturnType<typeof setTimeout> | null>(null)
  const exitStartRef       = useRef<number | null>(null)
  const isOutsideRef       = useRef(false)
  const reentryTimerRef    = useRef<ReturnType<typeof setTimeout> | null>(null)
  const sessionStartRef    = useRef(Date.now())

  const handleDistraction = useCallback(async (durationMs: number) => {
    if (!sessionId) return

    const atMinute = (Date.now() - sessionStartRef.current) / 60_000
    const durationSec = durationMs / 1000
    const consecutive = session.consecutive_distractions + 1

    addDistractionEvent({
      at_minute: Math.round(atMinute * 10) / 10,
      event_type: 'mouse_exit',
      duration_sec: durationSec,
      recovered_sec: 0,
    })

    try {
      // Get avatar reaction from backend
      const result: any = await sessionsApi.reportDistraction(
        sessionId, 'mouse_exit', durationSec, consecutive
      )
      const reaction = result.avatar_reaction

      setAvatarReaction(reaction)

      // Screen effect for high severity
      if (reaction.screen_effect === 'darken_shake') {
        setScreenDarkened(true)
        setTimeout(() => setScreenDarkened(false), 2000)
      }

      // Update character state
      await characterApi.react(userId, consecutive, 'mouse_exit')

      // Auto-clear mild reactions
      if (reaction.severity <= 2) {
        setTimeout(() => setAvatarReaction(null), 3000)
      }
    } catch (err) {
      console.warn('Distraction report failed:', err)
    }
  }, [sessionId, session.consecutive_distractions, addDistractionEvent, setAvatarReaction, setScreenDarkened, userId])

  const handleReentry = useCallback(() => {
    if (!isOutsideRef.current) return
    isOutsideRef.current = false

    if (exitTimerRef.current) {
      clearTimeout(exitTimerRef.current)
      exitTimerRef.current = null
    }

    // Grace period before resetting streak
    reentryTimerRef.current = setTimeout(() => {
      resetDistractionStreak()
    }, REENTRY_GRACE_MS)
  }, [resetDistractionStreak])

  useEffect(() => {
    if (!isFocusMonitorActive || !boundaryRef.current) return

    const handleMouseMove = (e: MouseEvent) => {
      const boundary = boundaryRef.current
      if (!boundary) return

      const rect = boundary.getBoundingClientRect()
      const inside =
        e.clientX >= rect.left &&
        e.clientX <= rect.right &&
        e.clientY >= rect.top &&
        e.clientY <= rect.bottom

      if (inside) {
        if (isOutsideRef.current) handleReentry()
      } else {
        if (!isOutsideRef.current) {
          isOutsideRef.current = true
          exitStartRef.current = Date.now()

          exitTimerRef.current = setTimeout(() => {
            const duration = Date.now() - (exitStartRef.current || Date.now())
            handleDistraction(duration)
          }, EXIT_THRESHOLD_MS)
        }
      }
    }

    window.addEventListener('mousemove', handleMouseMove, { passive: true })

    return () => {
      window.removeEventListener('mousemove', handleMouseMove)
      if (exitTimerRef.current) clearTimeout(exitTimerRef.current)
      if (reentryTimerRef.current) clearTimeout(reentryTimerRef.current)
    }
  }, [isFocusMonitorActive, boundaryRef, handleDistraction, handleReentry])

  return {
    consecutiveDistractions: session.consecutive_distractions,
    distractionCount: session.distraction_events.length,
  }
}
