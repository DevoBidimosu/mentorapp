/**
 * Avatar Component
 * The floating character that watches the user.
 * Reacts to distraction with escalating animations.
 * Eyes track the mouse cursor within a limited range.
 */

import React, { useEffect, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useStore } from '@/store/useStore'

interface EyePosition { x: number; y: number }

const STAGE_COLORS: Record<number, string> = {
  1: '#4a9eff',  // calm blue
  2: '#f39c12',  // amber — awakening
  3: '#e74c3c',  // red — threatening
  4: '#8e44ad',  // purple — evolved
  5: '#c0392b',  // deep crimson — apex
}

const ANIMATION_VARIANTS = {
  idle: { scale: 1, rotate: 0 },
  glance: { rotate: [-2, 2, -2, 0], transition: { duration: 0.4 } },
  stare: { scale: [1, 1.05, 1], transition: { duration: 0.5, repeat: 2 } },
  stare_intense: { scale: [1, 1.12, 0.95, 1.08, 1], transition: { duration: 0.8 } },
  blade_sharpen: { rotate: [-5, 5, -5, 5, 0], scale: 1.1, transition: { duration: 0.6 } },
  doom_approach: { scale: [1, 1.3, 1.1, 1.4], transition: { duration: 1.5 } },
}

export function Avatar() {
  const { avatarReaction, user, isScreenDarkened } = useStore()
  const avatarRef = useRef<HTMLDivElement>(null)
  const [eyePos, setEyePos] = useState<EyePosition>({ x: 0, y: 0 })
  const [isVisible, setIsVisible] = useState(true)

  // Eye tracking — follows mouse within ±8px range
  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      if (!avatarRef.current) return
      const rect = avatarRef.current.getBoundingClientRect()
      const cx = rect.left + rect.width / 2
      const cy = rect.top + rect.height / 2
      const dx = e.clientX - cx
      const dy = e.clientY - cy
      const dist = Math.sqrt(dx * dx + dy * dy)
      const maxMove = 8
      const factor = Math.min(1, maxMove / (dist || 1))
      setEyePos({ x: dx * factor * 0.3, y: dy * factor * 0.3 })
    }
    window.addEventListener('mousemove', handleMouseMove, { passive: true })
    return () => window.removeEventListener('mousemove', handleMouseMove)
  }, [])

  const stage = user?.character_stage ?? 1
  const color = STAGE_COLORS[stage] || STAGE_COLORS[1]
  const animation = avatarReaction?.animation ?? 'idle'
  const severity = avatarReaction?.severity ?? 0

  return (
    <>
      {/* Screen darkening overlay for doom_approach */}
      <AnimatePresence>
        {isScreenDarkened && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 0.65 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
            style={{
              position: 'fixed', inset: 0, background: '#000',
              zIndex: 9998, pointerEvents: 'none',
            }}
          />
        )}
      </AnimatePresence>

      {/* Avatar */}
      <div className="avatar-container" ref={avatarRef}>
        <motion.div
          className={severity >= 4 ? 'animate-pulse-red' : 'animate-float'}
          animate={ANIMATION_VARIANTS[animation as keyof typeof ANIMATION_VARIANTS] || ANIMATION_VARIANTS.idle}
          style={{ cursor: 'default' }}
        >
          {/* Avatar SVG face */}
          <svg
            width="96"
            height="110"
            viewBox="0 0 96 110"
            xmlns="http://www.w3.org/2000/svg"
          >
            {/* Head */}
            <ellipse
              cx="48" cy="50" rx="42" ry="44"
              fill={stage >= 3 ? '#1a0a0a' : '#1a1a2e'}
              stroke={color}
              strokeWidth={severity >= 3 ? 3 : 1.5}
              filter={severity >= 3 ? `drop-shadow(0 0 12px ${color})` : undefined}
            />

            {/* Left eye */}
            <g transform={`translate(${30 + eyePos.x * 0.5}, ${42 + eyePos.y * 0.5})`}>
              <circle cx="0" cy="0" r="9" fill="#0d0d1a" stroke={color} strokeWidth="1.5" />
              <circle
                cx={eyePos.x * 0.4} cy={eyePos.y * 0.4} r="4.5"
                fill={color}
                opacity={severity >= 2 ? 1 : 0.7}
              />
              {severity >= 4 && (
                <circle cx={eyePos.x * 0.4} cy={eyePos.y * 0.4} r="2" fill="#fff" opacity="0.9" />
              )}
            </g>

            {/* Right eye */}
            <g transform={`translate(${66 + eyePos.x * 0.5}, ${42 + eyePos.y * 0.5})`}>
              <circle cx="0" cy="0" r="9" fill="#0d0d1a" stroke={color} strokeWidth="1.5" />
              <circle
                cx={eyePos.x * 0.4} cy={eyePos.y * 0.4} r="4.5"
                fill={color}
                opacity={severity >= 2 ? 1 : 0.7}
              />
              {severity >= 4 && (
                <circle cx={eyePos.x * 0.4} cy={eyePos.y * 0.4} r="2" fill="#fff" opacity="0.9" />
              )}
            </g>

            {/* Eyebrows — angle based on severity */}
            <line
              x1="22" y1={severity >= 2 ? 30 : 33} x2="39" y2={severity >= 2 ? 34 : 33}
              stroke={color} strokeWidth="2.5" strokeLinecap="round"
            />
            <line
              x1="57" y1={severity >= 2 ? 34 : 33} x2="74" y2={severity >= 2 ? 30 : 33}
              stroke={color} strokeWidth="2.5" strokeLinecap="round"
            />

            {/* Mouth */}
            {severity === 0 && (
              <line x1="36" y1="68" x2="60" y2="68" stroke={color} strokeWidth="2" strokeLinecap="round" />
            )}
            {severity === 1 && (
              <path d="M 36 68 Q 48 66 60 68" stroke={color} strokeWidth="2" fill="none" strokeLinecap="round" />
            )}
            {severity >= 2 && (
              <path d="M 36 70 Q 48 63 60 70" stroke={color} strokeWidth="2.5" fill="none" strokeLinecap="round" />
            )}
            {severity >= 4 && (
              // Teeth visible at doom level
              <>
                <path d="M 36 70 Q 48 63 60 70" stroke={color} strokeWidth="2.5" fill="none" strokeLinecap="round" />
                <rect x="41" y="66" width="4" height="5" fill={color} opacity="0.8" rx="1" />
                <rect x="47" y="66" width="4" height="5" fill={color} opacity="0.8" rx="1" />
                <rect x="53" y="66" width="4" height="5" fill={color} opacity="0.8" rx="1" />
              </>
            )}

            {/* Stage badge */}
            <text x="48" y="100" textAnchor="middle" fill={color} fontSize="9" fontFamily="monospace" opacity="0.7">
              {`LV.${user?.level ?? 1} | STG.${stage}`}
            </text>
          </svg>

          {/* Reaction message bubble */}
          <AnimatePresence>
            {avatarReaction?.message && (
              <motion.div
                key={avatarReaction.message}
                initial={{ opacity: 0, y: 8, scale: 0.9 }}
                animate={{ opacity: 1, y: 0, scale: 1 }}
                exit={{ opacity: 0, y: -8, scale: 0.9 }}
                transition={{ duration: 0.25 }}
                style={{
                  position: 'absolute',
                  right: '110%',
                  top: '30%',
                  background: severity >= 4 ? '#c0392b' : '#1a1a2e',
                  border: `1px solid ${color}`,
                  borderRadius: '8px',
                  padding: '6px 12px',
                  whiteSpace: 'nowrap',
                  color: '#e8edf3',
                  fontSize: severity >= 4 ? '11px' : '12px',
                  fontFamily: 'JetBrains Mono, monospace',
                  letterSpacing: '0.03em',
                  maxWidth: '220px',
                  boxShadow: severity >= 3 ? `0 0 16px ${color}60` : 'none',
                }}
              >
                {avatarReaction.message}
              </motion.div>
            )}
          </AnimatePresence>
        </motion.div>
      </div>
    </>
  )
}
