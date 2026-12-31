import React, { useEffect, useRef, useState } from 'react'
import { getMessages, streamChat, uploadResume } from '../api.js'
import MessageBubble from './Message.jsx'

export default function ChatPane({ convId, onConversationsChanged }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [streamText, setStreamText] = useState('')
  const [notice, setNotice] = useState('')
  const bottomRef = useRef(null)
  const fileRef = useRef(null)

  useEffect(() => {
    if (!convId) return
    setMessages([])
    getMessages(convId).then(setMessages).catch((e) => setNotice(e.message))
  }, [convId])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamText])

  async function send() {
    const text = input.trim()
    if (!text || !convId || streaming) return
    setInput('')
    setStreaming(true)
    setStreamText('')
    setMessages((m) => [...m, { id: `u-${Date.now()}`, role: 'user', content: text }])

    let acc = ''
    try {
      await streamChat(convId, text, (ev) => {
        if (ev.type === 'token') { acc += ev.text; setStreamText(acc) }
        else if (ev.type === 'done') {
          setMessages((m) => [...m, {
            id: ev.message_id, role: 'assistant', content: acc,
            category: ev.category,
            usage: ev.usage && (ev.usage.input || ev.usage.output)
              ? { ...ev.usage, cost_inr: ev.cost_inr } : null,
          }])
          setStreamText('')
          onConversationsChanged()
        } else if (ev.type === 'error') {
          setNotice(`Something went wrong: ${ev.error}`)
          setStreamText('')
        }
      })
    } catch (e) {
      setNotice(e.message)
    } finally {
      setStreaming(false)
      setStreamText('')
    }
  }

  async function attach(file) {
    if (!file || !convId || streaming) return
    setStreaming(true)
    setNotice(`📎 Analyzing ${file.name}…`)
    setMessages((m) => [...m, {
      id: `u-file-${Date.now()}`, role: 'user', content: `📎 ${file.name}`,
      meta: { attachment: file.name },
    }])
    try {
      const res = await uploadResume(convId, file)
      setNotice('')
      setMessages((m) => [...m, {
        id: res.assistant_message_id, role: 'assistant', content: res.summary,
        category: 'jobs',
        meta: { profile: res.profile, jobs: res.jobs, mcp_status: res.mcp_status },
      }])
      onConversationsChanged()
    } catch (e) {
      setNotice(`Resume upload failed: ${e.message}`)
    } finally {
      setStreaming(false)
    }
  }

  if (!convId) {
    return (
      <main className="chat-pane">
        <Header />
        <div className="messages" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ textAlign: 'center', color: 'var(--text-sub)', background: '#fff', padding: '22px 30px', borderRadius: 12, boxShadow: 'var(--shadow)' }}>
            <div style={{ fontSize: 30, marginBottom: 8 }}>🤖</div>
            <b>Pick a chat or start a new one.</b>
            <div style={{ fontSize: 13, marginTop: 6 }}>
              Try: “What is the AI FDE Accelerator?” · “Who founded Alumnx?” · attach a resume (PDF/DOCX)
            </div>
          </div>
        </div>
      </main>
    )
  }

  return (
    <main className="chat-pane">
      <Header />
      <div className="messages">
        <div className="date-div"><span>Today</span></div>
        {messages.map((m) => (
          <MessageBubble key={m.id} msg={m} onRated={onConversationsChanged} />
        ))}
        {streamText && (
          <div className="msg-row in">
            <div className="bubble">{streamText}</div>
          </div>
        )}
        {streaming && !streamText && (
          <div className="msg-row in">
            <div className="bubble"><div className="typing"><span /><span /><span /></div></div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {notice && (
        <div style={{ padding: '4px 20px 0', fontSize: 12, color: 'var(--text-sub)' }}>{notice}</div>
      )}

      <div className="composer">
        <button className="attach-btn" title="Attach resume (PDF/DOCX)"
                onClick={() => fileRef.current?.click()} disabled={streaming}>📎</button>
        <input
          ref={fileRef} type="file" accept=".pdf,.docx" style={{ display: 'none' }}
          onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; if (f) attach(f) }}
        />
        <input
          type="text" placeholder="Type a message" value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === 'Enter') send() }}
          disabled={streaming}
        />
        <button className="send-btn" onClick={send} disabled={streaming || !input.trim()}>➤</button>
      </div>
    </main>
  )
}

function Header() {
  return (
    <div className="chat-header">
      <div className="avatar">🤖</div>
      <div>
        <div className="name">Alumnx AI Labs Agent</div>
        <div className="status">online · answers from the Knowledge Base</div>
      </div>
    </div>
  )
}
