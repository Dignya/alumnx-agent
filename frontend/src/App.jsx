import React, { useEffect, useState } from 'react'
import { getToken, login, me } from './api.js'
import Sidebar from './components/Sidebar.jsx'
import ChatPane from './components/ChatPane.jsx'
import Dashboard from './components/Dashboard.jsx'

export default function App() {
  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)
  const [view, setView] = useState('chat')          // chat | dashboard
  const [conversations, setConversations] = useState([])
  const [activeConv, setActiveConv] = useState(null)

  useEffect(() => {
    if (!getToken()) { setBooting(false); return }
    me().then(setUser).catch(() => {}).finally(() => setBooting(false))
  }, [])

  async function handleLogin(name) {
    const u = await login(name)
    setUser(u)
  }

  if (booting) return <div className="login-wrap"><div className="login-card"><p>Loading…</p></div></div>

  if (!user) return <Login onLogin={handleLogin} />

  return (
    <div className="app">
      <Sidebar
        user={user}
        conversations={conversations}
        setConversations={setConversations}
        activeConv={activeConv}
        setActiveConv={setActiveConv}
        view={view}
        setView={setView}
      />
      {view === 'chat' ? (
        <ChatPane
          key={activeConv || 'none'}
          user={user}
          convId={activeConv}
          onConversationsChanged={() => setConversations(Date.now())}
        />
      ) : (
        <Dashboard />
      )}
    </div>
  )
}

function Login({ onLogin }) {
  const [name, setName] = useState('')
  return (
    <div className="login-wrap">
      <div className="login-card">
        <div className="logo">🤖</div>
        <h1>Alumnx AI Labs Agent</h1>
        <p>
          Ask about programs, cohorts and the FDE Talent Hunt — or upload your
          resume for job recommendations. Knowledge comes straight from the
          Alumnx Knowledge Base.
        </p>
        <form onSubmit={(e) => { e.preventDefault(); if (name.trim()) onLogin(name.trim()) }}>
          <input
            placeholder="Your name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            autoFocus
          />
          <button type="submit">Start chatting</button>
        </form>
      </div>
    </div>
  )
}
