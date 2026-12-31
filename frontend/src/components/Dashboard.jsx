import React, { useEffect, useState } from 'react'
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { getAnalytics, getBudget } from '../api.js'

const COLORS = { happy: '#00a884', neutral: '#e0b640', unhappy: '#e08080' }

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [budget, setBudget] = useState(null)

  useEffect(() => {
    getAnalytics().then(setData).catch(() => {})
    getBudget().then(setBudget).catch(() => {})
  }, [])

  if (!data) {
    return <div className="dashboard"><h2>Analytics</h2><p className="sub">Loading…</p></div>
  }

  const { kpis, categories, sentiment, stages, daily, conversations } = data
  const humanData = Object.entries(sentiment.human).map(([k, v]) => ({ name: k, value: v }))
  const aiData = Object.entries(sentiment.ai_evaluated).map(([k, v]) => ({ name: k, value: v }))
  const budgetInfo = budget?.usage

  return (
    <div className="dashboard">
      <h2>Analytics dashboard</h2>
      <p className="sub">
        Question types, sentiment (human vs AI-evaluated, always separate), and
        token consumption with estimated costs — model {kpis.model}.
      </p>

      <div className="kpi-grid">
        <Kpi label="Messages" value={kpis.total_messages}
             note={`${kpis.user_messages} user · ${kpis.assistant_messages} assistant`} />
        <Kpi label="Total tokens"
             value={`${((kpis.total_input_tokens + kpis.total_output_tokens) / 1000).toFixed(1)}k`}
             note={`${kpis.total_input_tokens.toLocaleString()} in · ${kpis.total_output_tokens.toLocaleString()} out`} />
        <Kpi label="Estimated cost" value={`₹${kpis.total_cost_inr.toFixed(2)}`}
             note={`$${kpis.total_cost_usd.toFixed(4)}`} />
        <Kpi label="Feedback rate" value={`${Math.round(kpis.feedback_rate * 100)}%`}
             note="human ratings / assistant replies" />
        {budgetInfo && (
          <Kpi label="API budget left"
               value={budgetInfo.remaining_usd != null ? `$${(+budgetInfo.remaining_usd).toFixed(2)}` : '—'}
               note={`of $${(+ (budgetInfo.budget_usd ?? 0.55)).toFixed(2)} (₹50)`} />
        )}
      </div>

      <div className="panel-grid">
        <Panel title="What users ask" sub="question categories, tagged at answer time">
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={categories}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef0f2" />
              <XAxis dataKey="category" tick={{ fontSize: 11, fill: '#667781' }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#667781' }} />
              <Tooltip />
              <Bar dataKey="count" fill="#00a884" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Panel>

        <Panel title="Sentiment" sub="human feedback and AI-evaluated, clearly separated">
          <div style={{ display: 'flex', gap: 10 }}>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 12, marginBottom: 4 }}>
                Human provided <span className="src-tag human">HUMAN</span>
              </div>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={humanData} dataKey="value" nameKey="name"
                       innerRadius={45} outerRadius={70} paddingAngle={3}>
                    {humanData.map((d) => <Cell key={d.name} fill={COLORS[d.name]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ fontSize: 12, marginBottom: 4 }}>
                No feedback given <span className="src-tag ai">AI-EVALUATED</span>
              </div>
              <ResponsiveContainer width="100%" height={200}>
                <PieChart>
                  <Pie data={aiData} dataKey="value" nameKey="name"
                       innerRadius={45} outerRadius={70} paddingAngle={3}>
                    {aiData.map((d) => <Cell key={d.name} fill={COLORS[d.name]} />)}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 16, fontSize: 12, marginTop: 4 }}>
            {Object.entries(COLORS).map(([k, c]) => (
              <span key={k} style={{ display: 'inline-flex', alignItems: 'center', gap: 5, color: '#667781' }}>
                <span style={{ width: 9, height: 9, borderRadius: '50%', background: c, display: 'inline-block' }} />
                {k}
              </span>
            ))}
          </div>
        </Panel>

        <Panel title="Token consumption & cost" sub="per day, input + output, ₹ estimated">
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={daily}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef0f2" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#667781' }} />
              <YAxis tick={{ fontSize: 11, fill: '#667781' }} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="tokens" stroke="#33517a" strokeWidth={2} />
              <Line type="monotone" dataKey="cost_inr" stroke="#00a884" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </Panel>

        <Panel title="Cost by pipeline stage" sub="where the tokens go">
          <table className="conv-table">
            <thead>
              <tr><th>Stage</th><th>Model</th><th>In</th><th>Out</th><th>Cost ₹</th></tr>
            </thead>
            <tbody>
              {stages.map((s) => (
                <tr key={s.stage + s.model}>
                  <td>{s.stage}</td><td style={{ color: '#667781' }}>{s.model}</td>
                  <td>{s.input_tokens.toLocaleString()}</td>
                  <td>{s.output_tokens.toLocaleString()}</td>
                  <td>{s.cost_inr.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>

        <Panel title="Conversations" sub="per-conversation analytics" wide>
          <table className="conv-table">
            <thead>
              <tr><th>Chat</th><th>Msgs</th><th>Tokens</th><th>Cost ₹</th>
                  <th>Sentiment</th><th>Source</th></tr>
            </thead>
            <tbody>
              {conversations.map((c) => (
                <tr key={c.id}>
                  <td>{c.title}</td><td>{c.messages}</td>
                  <td>{c.tokens.toLocaleString()}</td>
                  <td>{c.cost_inr.toFixed(3)}</td>
                  <td>{c.sentiment ?? '—'}</td>
                  <td>
                    {c.feedback_source
                      ? <span className={`src-tag ${c.feedback_source === 'human' ? 'human' : 'ai'}`}>
                          {c.feedback_source}
                        </span>
                      : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Panel>
      </div>
    </div>
  )
}

function Kpi({ label, value, note }) {
  return (
    <div className="kpi">
      <div className="k-label">{label}</div>
      <div className="k-value">{value}</div>
      {note && <div className="k-note">{note}</div>}
    </div>
  )
}

function Panel({ title, sub, children, wide }) {
  return (
    <div className="panel" style={wide ? { gridColumn: '1 / -1' } : undefined}>
      <h3>{title}</h3>
      <div className="p-sub">{sub}</div>
      {children}
    </div>
  )
}
