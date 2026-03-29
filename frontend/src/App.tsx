/**
 * MentorApp — Root component with routing and layout
 */

import React, { useEffect } from 'react'
import { BrowserRouter, Routes, Route, NavLink, Navigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { Toaster } from 'react-hot-toast'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { LayoutDashboard, FolderKanban, Brain, Gamepad2, BookOpen, Settings } from 'lucide-react'

import { Avatar } from '@/components/Avatar/Avatar'
import { Dashboard } from '@/components/Dashboard/Dashboard'
import { MentorChat } from '@/components/Mentor/MentorChat'
import { useStore } from '@/store/useStore'
import '@/styles/globals.css'

const queryClient = new QueryClient()

const NAV_ITEMS = [
  { href: '/',         label: 'Dashboard', icon: LayoutDashboard },
  { href: '/projects', label: 'Projects',  icon: FolderKanban },
  { href: '/mentor',   label: 'Mentor',    icon: Brain },
  { href: '/quiz',     label: 'Quiz',      icon: BookOpen },
  { href: '/archive',  label: 'Archive',   icon: Gamepad2 },
]

function Placeholder({ title, color = 'var(--accent-cyan)' }: { title: string; color?: string }) {
  return (
    <div style={{ padding: '48px', textAlign: 'center' }}>
      <h2 style={{ fontFamily: 'var(--font-display)', fontSize: '2.5rem', color }}>{title}</h2>
      <p style={{ color: 'rgba(232,237,243,0.4)', marginTop: '12px' }}>Coming soon — in active development.</p>
    </div>
  )
}

function Layout({ children }: { children: React.ReactNode }) {
  const { user, session } = useStore()

  return (
    <div style={{ display: 'flex', minHeight: '100vh' }}>
      {/* Sidebar nav */}
      <nav style={{
        width: '220px', flexShrink: 0,
        background: 'var(--bg-surface)',
        borderRight: '1px solid rgba(255,255,255,0.06)',
        display: 'flex', flexDirection: 'column', padding: '24px 0',
        position: 'sticky', top: 0, height: '100vh',
      }}>
        {/* Logo */}
        <div style={{ padding: '0 24px 32px' }}>
          <div style={{ fontFamily: 'var(--font-display)', fontSize: '1.6rem', color: 'var(--accent-cyan)', letterSpacing: '0.04em' }}>
            MENTOR
          </div>
          <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.65rem', color: 'rgba(232,237,243,0.3)', marginTop: '2px' }}>
            APP v1.2
          </div>
        </div>

        {/* Nav links */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '4px', padding: '0 12px' }}>
          {NAV_ITEMS.map(({ href, label, icon: Icon }) => (
            <NavLink
              key={href}
              to={href}
              end={href === '/'}
              style={({ isActive }) => ({
                display: 'flex', alignItems: 'center', gap: '10px',
                padding: '10px 12px', borderRadius: '8px',
                textDecoration: 'none',
                color: isActive ? 'var(--accent-cyan)' : 'rgba(232,237,243,0.5)',
                background: isActive ? 'rgba(0,210,255,0.08)' : 'transparent',
                fontSize: '0.88rem',
                fontFamily: 'var(--font-body)',
                fontWeight: isActive ? 600 : 400,
                transition: 'all 0.15s',
              })}
            >
              {({ isActive }) => (
                <>
                  <Icon size={16} />
                  {label}
                  {isActive && (
                    <motion.div
                      layoutId="nav-indicator"
                      style={{ marginLeft: 'auto', width: 4, height: 4, borderRadius: '50%', background: 'var(--accent-cyan)' }}
                    />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </div>

        {/* User info */}
        {user && (
          <div style={{ padding: '16px 24px', borderTop: '1px solid rgba(255,255,255,0.06)' }}>
            <div style={{ fontFamily: 'var(--font-mono)', fontSize: '0.75rem', color: 'var(--accent-cyan)' }}>
              {user.username}
            </div>
            <div style={{ fontSize: '0.7rem', color: 'rgba(232,237,243,0.4)', marginTop: '2px' }}>
              Level {user.level} · {user.total_xp} XP
            </div>
            {session.is_active && (
              <div style={{
                marginTop: '8px', padding: '4px 8px', borderRadius: '4px',
                background: 'rgba(46,204,113,0.12)', border: '1px solid rgba(46,204,113,0.3)',
                fontSize: '0.65rem', color: 'var(--accent-green)', fontFamily: 'var(--font-mono)',
              }}>
                ● SESSION ACTIVE
              </div>
            )}
          </div>
        )}
      </nav>

      {/* Main content */}
      <main style={{ flex: 1, overflowY: 'auto', background: 'var(--bg-void)' }}>
        {children}
      </main>

      {/* Floating Avatar */}
      <Avatar />
    </div>
  )
}

export default function App() {
  const { setUser } = useStore()

  // Demo: seed a test user on mount if none exists
  useEffect(() => {
    const { user } = useStore.getState()
    if (!user) {
      setUser({
        id: 'demo-user',
        username: 'builder',
        level: 3,
        total_xp: 450,
        xp_to_next: 1000,
        streak_days: 5,
        session_count: 12,
        learning_style: 'project-first',
        current_focus: 'web dev',
        character_stage: 1,
      })
    }
  }, [setUser])

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/"         element={<Dashboard />} />
            <Route path="/mentor"   element={<MentorChat />} />
            <Route path="/projects" element={<Placeholder title="PROJECTS" color="var(--accent-cyan)" />} />
            <Route path="/quiz"     element={<Placeholder title="QUIZ ENGINE" color="var(--accent-amber)" />} />
            <Route path="/archive"  element={<Placeholder title="ARCHIVE" color="var(--accent-purple)" />} />
            <Route path="*"         element={<Navigate to="/" />} />
          </Routes>
        </Layout>
      </BrowserRouter>
      <Toaster
        position="top-right"
        toastOptions={{
          style: {
            background: 'var(--bg-card)',
            color: 'var(--accent-white)',
            border: '1px solid rgba(255,255,255,0.1)',
            fontFamily: 'var(--font-body)',
          },
        }}
      />
    </QueryClientProvider>
  )
}
