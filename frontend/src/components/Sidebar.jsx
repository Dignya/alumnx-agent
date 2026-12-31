import React, { useEffect, useState } from 'react'
import { listConversations, newConversation } from '../api.js'

export default function Sidebar({ user, conversations, setConversations,
                                  activeConv, setActiveConv, view, setView }) {
  const [list, setList] = useState([])

  useEffect(() => {
    listConversations().then(setList).catch(() => {})
  }, [conversations])

  async function startNewChat() {
    const c = await newConversation()
    setView('chat')
    setActiveConv(c.id)
  }

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="who">
          <div className="avatar">{(user.name || '?')[0].toUpperCase()}</div>
          <div>
            <div className="name">{user.name}</div>
            <div className="status">signed in</div>
          </div>
        </div>
        <div className="tabs">
          <button
            className={`tab-btn ${view === 'chat' ? 'active' : ''}`}
            onClick={() => setView('chat')}>Chats</button>
          <button
            className={`tab-btn ${view === 'dashboard' ? 'active' : ''}`}
            onClick={() => setView('dashboard')}>Dashboard</button>
        </div>
      </div>

      <button className="new-chat" onClick={startNewChat}>＋ New chat</button>

      <div className="chat-list">
        {list.length === 0 && (
          <div style={{ padding: '24px 18px', fontSize: 13, color: 'var(--text-sub)' }}>
            No conversations yet. Start one — ask about a program, or upload a resume.
          </div>
        )}
        {list.map((c) => (
          <div
            key={c.id}
            className={`chat-item ${activeConv === c.id && view === 'chat' ? 'active' : ''}`}
            onClick={() => { setActiveConv(c.id); setView('chat') }}
          >
            <div className="avatar" style={{ background: '#54656f' }}>💬</div>
            <div className="ci-body">
              <div className="ci-row">
                <span className="ci-title">{c.title}</span>
                <span className="ci-time">
                  {new Date(c.updated_at).toLocaleDateString([], { day: 'numeric', month: 'short' })}
                </span>
              </div>
              <div className="ci-preview">
                {c.last_message ? `${c.last_message.role === 'user' ? '' : ''}${c.last_message.content}` : '…'}
              </div>
            </div>
          </div>
        ))}
      </div>
    </aside>
  )
}
