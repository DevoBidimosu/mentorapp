/**
 * Dashboard — Main view showing user stats, current project, and quick actions
 */

import React from 'react'
import { motion } from 'framer-motion'
import { useStore } from '@/store/useStore'
import { BookOpen, Zap, Target, Flame, Brain } from 'lucide-react'

const stagger = {
  container: { animate: { transition: { staggerChildren: 0.08 } } },
  item: {
    initial: { opacity: 0, y: 16 },
    animate: { opacity: 1, y: 0 },
  },
}

export function Dashboard() {
  const { user } = useStore()

  if (!user) {
    return (
      <div style={{ padding: '48px', textAlign: 'center', color: 'rgba(232,237,243,0.5)' }}>
        Loading your workspace...
      </div>
    )
  }

  const xpPct = Math.min(100, (user.total_xp / user.xp_to_next) * 100)

  return (
    <motion.div
      variants={stagger.container}
      initial="initial"
      animate="animate"
      style={{ padding: '32px', maxWidth: '1200px', margin: '0 auto' }}
    >
      {/* Header */}
      <motion.div variants={stagger.item} style={{ marginBottom: '32px' }}>
        <h1 style={{
          fontFamily: 'var(--font-display)',
          fontSize: '3rem',
          color: 'var(--accent-cyan)',
          letterSpacing: '0.05em',
          lineHeight: 1,
        }}>
          WELCOME BACK
        </h1>
        <p style={{ color: 'rgba(232,237,243,0.6)', marginTop: '8px', fontSize: '1.1rem' }}>
          {user.username} · Level {user.level} Maker
        </p>
      </motion.div>

      {/* Stats row */}
      <motion.div
        variants={stagger.item}
        style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px', marginBottom: '32px' }}
      >
        <StatCard icon={<Zap size={20} />} label="Total XP" value={user.total_xp.toLocaleString()} color="var(--accent-purple)" />
        <StatCard icon={<Flame size={20} />} label="Streak" value={`${user.streak_days}d`} color="var(--accent-amber)" />
        <StatCard icon={<Target size={20} />} label="Sessions" value={user.session_count} color="var(--accent-cyan)" />
        <StatCard icon={<Brain size={20} />} label="Focus hrs" value={`${Math.round(user.session_count * 0.8)}h`} color="var(--accent-green)" />
      </motion.div>

      {/* XP Progress */}
      <motion.div variants={stagger.item} className="card" style={{ marginBottom: '24px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px' }}>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.85rem', color: 'var(--accent-cyan)' }}>
            LEVEL {user.level} PROGRESS
          </span>
          <span style={{ fontFamily: 'var(--font-mono)', fontSize: '0.85rem', color: 'rgba(232,237,243,0.5)' }}>
            {user.total_xp} / {user.xp_to_next} XP
          </span>
        </div>
        <div className="xp-bar">
          <motion.div
            className="xp-fill"
            initial={{ width: 0 }}
            animate={{ width: `${xpPct}%` }}
            transition={{ duration: 1, ease: 'easeOut' }}
          />
        </div>
      </motion.div>

      {/* Quick actions */}
      <motion.div variants={stagger.item} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
        <ActionCard
          title="NEW PROJECT"
          subtitle="Generate 3 tailored briefs"
          icon={<BookOpen size={24} />}
          href="/projects"
          color="var(--accent-cyan)"
        />
        <ActionCard
          title="MENTOR CHAT"
          subtitle="Pick up where you left off"
          icon={<Brain size={24} />}
          href="/mentor"
          color="var(--accent-purple)"
        />
      </motion.div>
    </motion.div>
  )
}

function StatCard({ icon, label, value, color }: {
  icon: React.ReactNode
  label: string
  value: string | number
  color: string
}) {
  return (
    <div className="card" style={{ textAlign: 'center' }}>
      <div style={{ color, marginBottom: '8px' }}>{icon}</div>
      <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.8rem', color }}>
        {value}
      </div>
      <div style={{ fontSize: '0.75rem', color: 'rgba(232,237,243,0.5)', textTransform: 'uppercase', letterSpacing: '0.08em' }}>
        {label}
      </div>
    </div>
  )
}

function ActionCard({ title, subtitle, icon, href, color }: {
  title: string; subtitle: string; icon: React.ReactNode; href: string; color: string
}) {
  return (
    <a
      href={href}
      className="card"
      style={{
        display: 'flex', alignItems: 'center', gap: '16px',
        textDecoration: 'none', cursor: 'pointer',
        border: `1px solid ${color}30`,
        transition: 'border-color 0.2s, box-shadow 0.2s',
      }}
      onMouseEnter={(e) => {
        (e.currentTarget as HTMLElement).style.borderColor = color
        ;(e.currentTarget as HTMLElement).style.boxShadow = `0 0 20px ${color}25`
      }}
      onMouseLeave={(e) => {
        (e.currentTarget as HTMLElement).style.borderColor = `${color}30`
        ;(e.currentTarget as HTMLElement).style.boxShadow = 'none'
      }}
    >
      <div style={{ color, padding: '12px', background: `${color}15`, borderRadius: '8px' }}>
        {icon}
      </div>
      <div>
        <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.3rem', color }}>
          {title}
        </div>
        <div style={{ fontSize: '0.85rem', color: 'rgba(232,237,243,0.5)', marginTop: '4px' }}>
          {subtitle}
        </div>
      </div>
    </a>
  )
}
