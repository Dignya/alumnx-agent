import React, { useState } from 'react'
import { sendFeedback } from '../api.js'

const FB = [
  { key: 'happy', icon: '👍', cls: 'sel-happy' },
  { key: 'neutral', icon: '😐', cls: 'sel-neutral' },
  { key: 'unhappy', icon: '👎', cls: 'sel-unhappy' },
]

function fmtInr(v) {
  // Rs 0.05 for typical replies; more decimals for sub-paisa costs
  return v >= 0.01 ? v.toFixed(2) : v.toFixed(4)
}

export default function MessageBubble({ msg, onRated }) {
  const [rating, setRating] = useState(msg.feedback?.rating || null)
  const isUser = msg.role === 'user'

  const time = new Date(msg.created_at || Date.now())
    .toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })

  async function rate(r) {
    setRating(r)
    try {
      await sendFeedback(msg.id, r)
      onRated?.()
    } catch { /* keep optimistic UI */ }
  }

  return (
    <>
      <div className={`msg-row ${isUser ? 'out' : 'in'}`}>
        <div className="bubble">
          {msg.content}
          <div className="meta-row">
            {msg.usage && (
              <span className="tok-chip" title="tokens & estimated cost for this reply">
                {msg.usage.input + msg.usage.output >= 1000
                  ? `${((msg.usage.input + msg.usage.output) / 1000).toFixed(1)}k tok`
                  : `${msg.usage.input + msg.usage.output} tok`}
                {' · ₹'}{fmtInr(msg.usage.cost_inr ?? 0)}
              </span>
            )}
            <span>{time}</span>
            {isUser && <span className="ticks">✓✓</span>}
          </div>

          {!isUser && msg.meta?.profile && <ProfileCard profile={msg.meta.profile} />}
          {!isUser && msg.meta?.jobs?.length > 0 && (
            <div className="cards">
              {msg.meta.jobs.map((j, i) => <JobCard key={i} job={j} />)}
            </div>
          )}
        </div>
      </div>

      {!isUser && Number.isInteger(msg.id) && (
        <div className="msg-extras">
          <span className="fb-label">
            {rating ? 'Your feedback' : 'Was this helpful?'}
          </span>
          {FB.map((f) => (
            <button
              key={f.key}
              className={`fb-btn ${rating === f.key ? f.cls : ''}`}
              onClick={() => rate(f.key)}
              title={f.key}
            >{f.icon}</button>
          ))}
          {msg.feedback?.source === 'ai_evaluated' && !rating && (
            <span className="fb-source" title="inferred by the agent - rate to override">
              AI-evaluated: {msg.feedback.rating}
            </span>
          )}
          {rating && msg.feedback?.source === 'ai_evaluated' && (
            <span className="fb-source">overrides AI</span>
          )}
        </div>
      )}
    </>
  )
}

function JobCard({ job }) {
  return (
    <div className="job-card">
      <div className="jc-top">
        <div>
          <div className="jc-title">{job.title}</div>
          <div className="jc-sub">
            {[job.company, job.location].filter(Boolean).join(' · ')}
          </div>
        </div>
        <span className="fit-badge">{job.fit_score}% fit</span>
      </div>
      {job.matched_skills?.length > 0 && (
        <div className="skill-chips">
          {job.matched_skills.map((s) => (
            <span key={s} className="skill-chip match">{s}</span>
          ))}
        </div>
      )}
      {job.link && (
        <a className="job-link" href={job.link} target="_blank" rel="noreferrer">
          View job ↗
        </a>
      )}
    </div>
  )
}

function ProfileCard({ profile }) {
  const targetRoles = Array.isArray(profile.target_roles) ? profile.target_roles : []

  return (
    <div className="profile-card">
      <b>Resume profile</b> — {profile.seniority} level
      {profile.years_of_experience ? ` · ${profile.years_of_experience} yrs` : ''}
      {profile.education ? ` · ${profile.education}` : ''}
      <div className="profile-target-roles">
        <b>Target roles:</b> {targetRoles.length > 0 ? targetRoles.join(', ') : 'not detected'}
      </div>
      {profile.skills?.length > 0 && (
        <div className="skill-chips">
          {profile.skills.map((s) => <span key={s} className="skill-chip">{s}</span>)}
        </div>
      )}
    </div>
  )
}
