/**
 * MentorChat — Full mentor interface with mode switching
 */

import React, { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Send, BookOpen, HelpCircle, Code2 } from 'lucide-react'
import { useStore } from '@/store/useStore'
import { mentorApi } from '@/services/api'
import toast from 'react-hot-toast'

const MODE_CONFIG = {
  explainer:   { icon: BookOpen,   label: 'Explainer',   color: 'var(--accent-green)',  desc: 'Concepts first' },
  challenger:  { icon: HelpCircle, label: 'Challenger',  color: 'var(--accent-amber)',  desc: 'Socratic method' },
  'co-builder':{ icon: Code2,      label: 'Co-builder',  color: 'var(--accent-purple)', desc: 'Pair programming' },
}

export function MentorChat() {
  const { user, mentorMode, setMentorMode, conversation, addMessage, session } = useStore()
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [conversation])

  const sendMessage = async () => {
    if (!input.trim() || !user || loading) return

    const userMsg = {
      role: 'user' as const,
      content: input.trim(),
      timestamp: new Date().toISOString(),
    }
    addMessage(userMsg)
    setInput('')
    setLoading(true)

    try {
      const result: any = await mentorApi.chat({
        user_id: user.id,
        session_id: session.id || undefined,
        mode: mentorMode,
        conversation_history: conversation.map((m) => ({ role: m.role, content: m.content })),
        message: userMsg.content,
      })

      addMessage({
        role: 'assistant',
        content: result.response,
        timestamp: new Date().toISOString(),
      })
    } catch {
      toast.error('Mentor offline — try again')
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  const cfg = MODE_CONFIG[mentorMode]

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', maxWidth: '900px', margin: '0 auto', padding: '24px' }}>
      {/* Header */}
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontFamily: 'var(--font-display)', fontSize: '2rem', color: cfg.color }}>
          MENTOR — {cfg.label.toUpperCase()}
        </h2>

        {/* Mode switcher */}
        <div style={{ display: 'flex', gap: '8px', marginTop: '12px' }}>
          {(Object.entries(MODE_CONFIG) as [string, typeof cfg][]).map(([id, config]) => {
            const Icon = config.icon
            const active = mentorMode === id
            return (
              <button
                key={id}
                onClick={() => setMentorMode(id as typeof mentorMode)}
                style={{
                  display: 'flex', alignItems: 'center', gap: '6px',
                  padding: '6px 14px', borderRadius: '6px', cursor: 'pointer',
                  border: `1px solid ${active ? config.color : 'rgba(255,255,255,0.1)'}`,
                  background: active ? `${config.color}18` : 'transparent',
                  color: active ? config.color : 'rgba(232,237,243,0.5)',
                  fontSize: '0.8rem', fontFamily: 'var(--font-mono)',
                  transition: 'all 0.2s',
                }}
              >
                <Icon size={14} />
                {config.label}
              </button>
            )
          })}
        </div>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '16px', paddingBottom: '16px' }}>
        {conversation.length === 0 && (
          <div style={{ textAlign: 'center', marginTop: '60px', color: 'rgba(232,237,243,0.3)' }}>
            <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.5rem', marginBottom: '8px' }}>
              MENTOR STANDING BY
            </div>
            <div style={{ fontSize: '0.85rem' }}>{cfg.desc} · Ask anything about your project</div>
          </div>
        )}

        <AnimatePresence initial={false}>
          {conversation.map((msg, i) => (
            <motion.div
              key={i}
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              style={{
                display: 'flex',
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
              }}
            >
              <div
                style={{
                  maxWidth: '75%',
                  padding: '12px 16px',
                  borderRadius: '12px',
                  background: msg.role === 'user' ? `${cfg.color}20` : 'var(--bg-card)',
                  border: `1px solid ${msg.role === 'user' ? `${cfg.color}50` : 'rgba(255,255,255,0.06)'}`,
                  color: 'var(--accent-white)',
                  fontSize: '0.9rem',
                  lineHeight: 1.6,
                  whiteSpace: 'pre-wrap',
                  fontFamily: msg.role === 'assistant' ? 'var(--font-body)' : undefined,
                }}
              >
                {msg.role === 'assistant' && (
                  <div style={{ fontSize: '0.7rem', color: cfg.color, fontFamily: 'var(--font-mono)', marginBottom: '6px', textTransform: 'uppercase' }}>
                    Mentor · {cfg.label}
                  </div>
                )}
                {msg.content}
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {loading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            style={{ display: 'flex', gap: '4px', padding: '12px 16px', alignItems: 'center' }}
          >
            {[0, 1, 2].map((i) => (
              <motion.div
                key={i}
                animate={{ y: [0, -6, 0] }}
                transition={{ repeat: Infinity, duration: 0.8, delay: i * 0.15 }}
                style={{ width: 6, height: 6, borderRadius: '50%', background: cfg.color }}
              />
            ))}
          </motion.div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div style={{ display: 'flex', gap: '12px', alignItems: 'flex-end' }}>
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask the mentor... (Enter to send, Shift+Enter for newline)"
          rows={3}
          style={{
            flex: 1, resize: 'none', padding: '12px 16px',
            background: 'var(--bg-card)', border: '1px solid rgba(255,255,255,0.1)',
            borderRadius: '10px', color: 'var(--accent-white)', fontSize: '0.9rem',
            fontFamily: 'var(--font-body)', outline: 'none',
            transition: 'border-color 0.2s',
          }}
          onFocus={(e) => { e.target.style.borderColor = cfg.color }}
          onBlur={(e) => { e.target.style.borderColor = 'rgba(255,255,255,0.1)' }}
        />
        <button
          onClick={sendMessage}
          disabled={loading || !input.trim()}
          style={{
            padding: '14px 20px', borderRadius: '10px',
            background: loading || !input.trim() ? 'rgba(255,255,255,0.05)' : cfg.color,
            border: 'none', cursor: loading || !input.trim() ? 'default' : 'pointer',
            color: '#fff', transition: 'all 0.2s',
          }}
        >
          <Send size={18} />
        </button>
      </div>
    </div>
  )
}
