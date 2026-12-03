import React, { createContext, useContext, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Activity, ArrowDownRight, ArrowUpRight, ChartNoAxesCombined, Download, Flower2, Leaf, LogOut, Plus, Search, Settings, ShieldCheck, Shirt, Trash2 } from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import './styles.css'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api/v1'
const Auth = createContext(null)
const useAuth = () => useContext(Auth)

async function request(path, options = {}) {
  const token = localStorage.getItem('ts-token')
  const res = await fetch(`${API}${path}`, { ...options, headers: {
    'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...options.headers,
  } })
  if (!res.ok) {
    let detail = 'Something went wrong. Please try again.'
    try { detail = (await res.json()).detail || detail } catch {}
    throw new Error(detail)
  }
  return res.status === 204 ? null : res.json()
}

function App() {
  const [user, setUser] = useState(() => { try { return JSON.parse(localStorage.getItem('ts-user')) } catch { return null } })
  const [notice, setNotice] = useState('')
  const login = value => {
    setUser(value); localStorage.setItem('ts-user', JSON.stringify(value))
    window.history.replaceState({}, '', `/dashboard/${value.industry.toLowerCase()}`)
  }
  const logout = async () => {
    try { await request('/auth/logout', { method: 'POST' }) } catch {}
    localStorage.removeItem('ts-token'); localStorage.removeItem('ts-user'); setUser(null)
  }
  return <Auth.Provider value={{ user, setUser, login, logout, setNotice }}>
    {!user ? <AuthPage /> : <Shell notice={notice} setNotice={setNotice} />}
  </Auth.Provider>
}

function AuthPage() {
  const { login } = useAuth()
  const [register, setRegister] = useState(false)
  const [form, setForm] = useState({ name: '', email: '', password: '', industry: 'Fashion' })
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault(); setError(''); setBusy(true)
    try {
      const data = await request(`/auth/${register ? 'register' : 'login'}`, { method: 'POST', body: JSON.stringify(form) })
      localStorage.setItem('ts-token', data.access_token); login(data.user)
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <main className="auth-layout"><section className="hero"><Brand /><div className="hero-copy"><p className="eyebrow">TREND INTELLIGENCE</p><h1>See what’s<br />moving next.</h1><p>Understand what people are searching for, check the supporting evidence, and make clearer decisions for fashion and beauty.</p><div className="hero-tags"><span><Shirt size={15} /> Fashion</span><span><Flower2 size={15} /> Beauty</span></div></div><div className="hero-note">Search interest is a signal, not a promise of sales.</div></section><section className="auth-panel"><div className="auth-card"><div className="mobile-brand"><Brand /></div><p className="eyebrow">YOUR RESEARCH ACCOUNT</p><h2>{register ? 'Create your account' : 'Welcome back'}</h2><p className="muted">{register ? 'Set up a private space for your trend research.' : 'Sign in to continue to your dashboard.'}</p><form onSubmit={submit}>
    {register && <label>Your name<input required maxLength="120" value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} placeholder="Name" /></label>}
    <label>Email<input required type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} placeholder="you@example.com" /></label>
    <label>Password<input required type="password" minLength="10" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} placeholder="At least 10 characters" /></label>
    {register && <label>Choose your industry<select value={form.industry} onChange={e => setForm({ ...form, industry: e.target.value })}><option>Fashion</option><option>Beauty</option></select></label>}
    {error && <div className="error">{error}</div>}<button className="primary full" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'}</button>
  </form><p className="switch">{register ? 'Already have an account?' : 'New to TrendSense?'} <button onClick={() => setRegister(!register)}>{register ? 'Sign in' : 'Create account'}</button></p><p className="small-note">Search interest does not guarantee sales or commercial success.</p></div></section></main>
}

function Brand() { return <div className="brand"><span className="brand-mark"><Leaf size={19} /></span> TrendSense</div> }

const NAV = [
  ['Overview', ChartNoAxesCombined], ['Keywords', Search], ['Trend checks', ShieldCheck],
  ['New forecast', Activity], ['Past runs', CircleIcon], ['Reports', Download], ['Profile & settings', Settings],
]
function CircleIcon(props) { return <span className="circle-icon" {...props}>◷</span> }

function Shell({ notice, setNotice }) {
  const { user, logout } = useAuth()
  const [page, setPage] = useState('Overview'); const [summary, setSummary] = useState(null)
  const [keywords, setKeywords] = useState([]); const [runs, setRuns] = useState([]); const [loading, setLoading] = useState(true)
  async function refresh(showLoading = true) {
    if (showLoading) setLoading(true)
    try {
      const [s, k, r] = await Promise.all([request('/dashboard/summary'), request('/keywords'), request('/forecast-runs')])
      setSummary(s); setKeywords(k); setRuns(r)
    } catch (err) { setNotice(err.message) } finally { setLoading(false) }
  }
  useEffect(() => { refresh() }, [page])
  useEffect(() => { if (!notice) return; const timer = setTimeout(() => setNotice(''), 4500); return () => clearTimeout(timer) }, [notice])
  useEffect(() => {
    if (!runs.some(run => run.status === 'queued' || run.status === 'running')) return
    const timer = setInterval(() => request('/forecast-runs').then(setRuns).catch(err => setNotice(err.message)), 4000)
    return () => clearInterval(timer)
  }, [runs])
  const title = page
  return <div className="app-shell"><aside className="sidebar"><Brand /><div className="workspace-label">YOUR ACCOUNT</div><div className="industry-chip">{user.industry === 'Fashion' ? <Shirt size={15} /> : <Flower2 size={15} />}{user.industry}</div>
    <nav>{NAV.map(([label, Icon]) => <button key={label} className={`nav-item ${page === label ? 'selected' : ''}`} onClick={() => setPage(label)}><Icon />{label}</button>)}</nav>
    <div className="sidebar-bottom"><div className="user-card"><span className="avatar">{user.name?.[0]?.toUpperCase()}</span><div><b>{user.name}</b><small>{user.email}</small></div><button className="icon-button" onClick={logout} aria-label="Sign out"><LogOut size={16} /></button></div></div>
  </aside><main className="main-area"><header className="topbar"><div><span className="breadcrumb">TrendSense /</span> <b>{title}</b></div><button className="industry-chip subtle" onClick={() => refresh()}><Activity size={14} /> {user.industry}</button></header>
    <div className="page-content">{notice && <div className="toast">{notice}<button onClick={() => setNotice('')}>×</button></div>}{loading ? <div className="loading-line">Loading your account…</div> :
      page === 'Overview' ? <Dashboard data={summary} runs={runs} setPage={setPage} /> :
      page === 'Keywords' ? <Keywords keywords={keywords} refresh={refresh} /> :
      page === 'Trend checks' ? <TrendChecks results={summary?.plain_results || []} setPage={setPage} /> :
      page === 'New forecast' ? <Forecast keywords={keywords.filter(k => k.is_active)} refresh={refresh} setPage={setPage} /> :
      page === 'Past runs' ? <RunHistory runs={runs} setPage={setPage} /> :
      page === 'Reports' ? <Reports runs={runs} /> :
      <ProfileSettings />}</div></main></div>
}

function Header({ eyebrow, title, sub, action }) { return <div className="page-heading"><div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p className="muted">{sub}</p></div>{action}</div> }

function Dashboard({ data, runs, setPage }) {
  const latest = data?.latest_results || []; const readable = data?.plain_results || []
  const [selected, setSelected] = useState('')
  const trend = latest.find(item => item.keyword === selected) || latest[0]
  const history = trend?.historical_series || []
  const chart = history.map(point => ({ date: String(point.date).slice(0, 10), observed: point.value, expected: null }))
  if (history.length) chart[chart.length - 1].expected = history[history.length - 1].value
  if (trend?.predicted_interest != null) chart.push({ date: String(trend.target_date || 'Outlook'), observed: null, expected: trend.predicted_interest })
  return <><Header eyebrow={`${data?.industry || ''} / OVERVIEW`} title={`Good day, ${useAuth().user.name.split(' ')[0]}`} sub="A clear view of the trends you are following." action={<button className="primary" onClick={() => setPage('New forecast')}><Plus size={16} /> Start a new run</button>} />
    <div className="stat-grid"><Stat title="Keywords you follow" value={data?.keyword_count ?? 0} icon={<Search />} /><Stat title="Rising attention" value={data?.rising ?? 0} icon={<ArrowUpRight />} tone="green" /><Stat title="Staying steady" value={data?.stable ?? 0} icon={<Activity />} /><Stat title="Falling attention" value={data?.declining ?? 0} icon={<ArrowDownRight />} tone="amber" /></div>
    <div className="content-grid"><section className="panel chart-panel"><div className="panel-title"><div><h3>Search interest and what may come next</h3><p>{trend?.keyword || 'Your latest saved results'}</p></div>{latest.length > 1 && <select aria-label="Choose a trend" value={trend?.keyword || ''} onChange={e => setSelected(e.target.value)}>{latest.map(item => <option key={item.keyword}>{item.keyword}</option>)}</select>}</div>
      {chart.length ? <ResponsiveContainer width="100%" height={270}><AreaChart data={chart}><defs><linearGradient id="observedFill" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#587d69" stopOpacity={.22} /><stop offset="95%" stopColor="#587d69" stopOpacity={0} /></linearGradient><linearGradient id="expectedFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#c38559" stopOpacity={.33} /><stop offset="100%" stopColor="#c38559" stopOpacity={.04} /></linearGradient></defs><CartesianGrid strokeDasharray="3 4" vertical={false} stroke="#e9e8e1" /><XAxis dataKey="date" tickLine={false} axisLine={false} tick={{ fontSize: 10, fill: '#77796f' }} minTickGap={24} /><YAxis tickLine={false} axisLine={false} tick={{ fontSize: 11, fill: '#77796f' }} domain={[0, 100]} /><Tooltip formatter={(value, name) => [value, name === 'observed' ? 'Observed interest' : 'Expected interest']} /><Area type="monotone" dataKey="observed" name="Observed interest" stroke="#557765" strokeWidth={2} fill="url(#observedFill)" connectNulls /><Area type="monotone" dataKey="expected" name="Expected interest" stroke="#b7794c" strokeWidth={2} strokeDasharray="6 4" fill="url(#expectedFill)" connectNulls />{history.length > 0 && <ReferenceLine x={String(history[history.length - 1].date).slice(0, 10)} stroke="#b7794c" strokeDasharray="4 4" label={{ value: 'Outlook starts', position: 'insideTopRight', fontSize: 9, fill: '#9b744d' }} />}</AreaChart></ResponsiveContainer> : <Empty title="No trend history yet" body="Start a run to collect search history and create an outlook." action={<button className="secondary" onClick={() => setPage('New forecast')}>Set up a run</button>} />}
      <p className="chart-footnote"><span className="legend-observed" /> Past search interest <span className="legend-expected" /> Expected movement · The shaded area marks the outlook. These figures are not sales.</p></section>
      <section className="panel recent-panel"><div className="panel-title"><div><h3>Recent activity</h3><p>Updates from your previous runs</p></div><button className="text-button" onClick={() => setPage('Past runs')}>See all</button></div>{runs.length ? runs.slice(0, 5).map(run => <div className="run-row" key={run.id}><span className={`run-indicator ${run.status}`} /><div><b>Trend check</b><small>{new Date(run.created_at).toLocaleString()} · {run.keyword_snapshot.length} trends</small></div><span className={`status ${run.status}`}>{statusLabel(run.status)}</span></div>) : <Empty title="Nothing here yet" body="Your completed runs will appear here." />}</section></div>
    <section className="panel results-panel"><div className="panel-title"><div><h3>Latest results</h3><p>Forecast direction, decision, lifecycle stage, and evidence check</p></div><button className="text-button" onClick={() => setPage('Trend checks')}>Open trend checks</button></div>{readable.length ? <div className="table-wrap"><table><thead><tr><th>Trend</th><th>Forecast</th><th>Decision</th><th>Current lifecycle stage</th><th>Authenticity check</th></tr></thead><tbody>{readable.map(item => <tr key={item.keyword}><td><b>{item.keyword}</b></td><td>{item.movement}</td><td>{item.decision}</td><td>{item.phase}</td><td>{item.authenticity}</td></tr>)}</tbody></table></div> : <Empty title="Your results will appear here" body="No saved results are available yet." />}</section>
  </>
}

function Stat({ title, value, icon, tone = '' }) { return <div className="stat-card"><div><p>{title}</p><b>{value}</b></div><span className={`stat-icon ${tone}`}>{icon}</span></div> }
function Empty({ title, body, action }) { return <div className="empty"><span className="empty-icon"><Activity size={20} /></span><b>{title}</b><p>{body}</p>{action}</div> }
function statusLabel(value) { return ({ queued: 'Waiting', running: 'In progress', completed: 'Ready', partially_completed: 'Partly ready', failed: 'Could not finish' })[value] || 'Not available' }

function TrendChecks({ results, setPage }) {
  return <><Header eyebrow="YOUR TREND REVIEW" title="Trend checks" sub="See what may happen next, what stage a trend is in, and how much the available evidence can confirm." />
    {results.length ? <div className="trend-card-grid">{results.map(item => <article className="panel trend-card" key={item.keyword}><div className="trend-card-head"><div><p className="eyebrow">TREND</p><h2>{item.keyword}</h2></div><span className="auth-pill"><ShieldCheck size={15} />{item.authenticity}</span></div><div className="trend-check-grid"><InfoBlock title="Forecast direction" value={item.movement} body={item.movement_note} /><InfoBlock title="Decision" value={item.decision} body={item.recommendation_note} /><InfoBlock title="Current lifecycle stage" value={item.phase} body={item.phase_note} /><InfoBlock title="How reliable is the attention?" value={item.authenticity} body={item.authenticity_note} /><InfoBlock title="What we reviewed" value={`${item.evidence_count || 0} dated items`} body={item.authenticity_source_note} /></div></article>)}</div> : <section className="panel"><Empty title="No trend checks yet" body="Complete a run to see the lifecycle stage and available authenticity evidence." action={<button className="secondary" onClick={() => setPage('New forecast')}>Start a run</button>} /></section>}
    <p className="small-note plain-note">“Not independently verified” means the system cannot confirm that attention is genuine. It does not mean the trend is fake. Search popularity is not proof of sales.</p>
  </>
}
function InfoBlock({ title, value, body }) { return <div className="info-block"><span>{title}</span><b>{value}</b><p>{body}</p></div> }

function Keywords({ keywords, refresh }) {
  const { setNotice } = useAuth(); const [text, setText] = useState(''); const [search, setSearch] = useState(''); const [busy, setBusy] = useState(false)
  async function add(event) { event.preventDefault(); setBusy(true); try { await request('/keywords/bulk', { method: 'POST', body: JSON.stringify({ keywords: text.split(/[\n,]/) }) }); setText(''); setNotice('Trends added to your list.'); refresh(false) } catch (err) { setNotice(err.message) } finally { setBusy(false) } }
  async function toggle(item) { try { await request(`/keywords/${item.id}/status?active=${!item.is_active}`, { method: 'PATCH' }); refresh(false) } catch (err) { setNotice(err.message) } }
  async function remove(item) { if (!confirm(`Remove “${item.value}”? Past results will be kept.`)) return; try { await request(`/keywords/${item.id}`, { method: 'DELETE' }); refresh(false) } catch (err) { setNotice(err.message) } }
  const shown = keywords.filter(item => item.value.toLowerCase().includes(search.toLowerCase()))
  return <><Header eyebrow="YOUR WATCHLIST" title="Trends to follow" sub="Add the search phrases you want to keep an eye on." /><div className="content-grid keyword-layout"><section className="panel add-panel"><h3>Add trends</h3><p className="muted">Enter one phrase per line, or separate phrases with commas.</p><form onSubmit={add}><textarea rows="5" placeholder={'quiet luxury\nglass skin'} value={text} onChange={e => setText(e.target.value)} /><button disabled={busy || !text.trim()} className="primary"><Plus size={16} /> Add to my list</button></form></section><section className="panel keyword-list"><div className="panel-title"><div><h3>My list <span className="count-pill">{keywords.length}</span></h3><p>Paused trends are left out of new runs.</p></div><div className="search-box"><Search size={15} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Find a trend" /></div></div>{shown.length ? <div>{shown.map(item => <div className="keyword-row" key={item.id}><div><b>{item.value}</b><small>Added {new Date(item.created_at).toLocaleDateString()}</small></div><button className={`toggle ${item.is_active ? 'on' : ''}`} onClick={() => toggle(item)} aria-label={`${item.is_active ? 'Pause' : 'Follow'} ${item.value}`} /><span className={`status ${item.is_active ? 'active' : 'inactive'}`}>{item.is_active ? 'Following' : 'Paused'}</span><button className="icon-button danger" onClick={() => remove(item)} aria-label={`Remove ${item.value}`}><Trash2 size={16} /></button></div>)}</div> : <Empty title="No trends on your list" body="Add a few phrases to get started." />}</section></div></>
}

function Forecast({ keywords, refresh, setPage }) {
  const { setNotice } = useAuth(); const [selected, setSelected] = useState([]); const [config, setConfig] = useState({ analysis_days: 90, test_days: 14, horizon_days: 2 }); const [busy, setBusy] = useState(false)
  async function start() { setBusy(true); try { const run = await request('/forecast-runs', { method: 'POST', body: JSON.stringify({ ...config, keyword_ids: selected }) }); setNotice(`Your run has started (run ${run.id}).`); refresh(false); setPage('Past runs') } catch (err) { setNotice(err.message) } finally { setBusy(false) } }
  return <><Header eyebrow="NEW TREND REVIEW" title="Choose what to review" sub="Pick trends and decide how much history to consider and how far ahead to look." /><div className="content-grid forecast-grid"><section className="panel"><div className="panel-title"><div><h3>1. Choose trends</h3><p>Only trends you are following can be selected.</p></div><button className="text-button" onClick={() => setSelected(selected.length === keywords.length ? [] : keywords.map(k => k.id))}>{selected.length === keywords.length ? 'Clear selection' : 'Select all'}</button></div>{keywords.length ? keywords.map(item => <label className="select-row" key={item.id}><input type="checkbox" checked={selected.includes(item.id)} onChange={e => setSelected(e.target.checked ? [...selected, item.id] : selected.filter(id => id !== item.id))} /><span>{item.value}</span></label>) : <Empty title="Add trends first" body="Your active trends will appear here." />}</section><section className="panel config-panel"><h3>2. Choose the time periods</h3><p className="muted">These settings control the amount of history and the length of the outlook.</p><label>Past history to review<div className="input-suffix"><input type="number" min="30" max="730" value={config.analysis_days} onChange={e => setConfig({ ...config, analysis_days: +e.target.value })} /><b>days</b></div></label><label>Past days held back to check the method<div className="input-suffix"><input type="number" min="2" max="180" value={config.test_days} onChange={e => setConfig({ ...config, test_days: +e.target.value })} /><b>days</b></div></label><label>How far ahead to look<div className="input-suffix"><input type="number" min="1" max="90" value={config.horizon_days} onChange={e => setConfig({ ...config, horizon_days: +e.target.value })} /><b>days</b></div></label><div className="config-summary"><b>Review summary</b><p>{selected.length} trends · {config.analysis_days} days of history · {config.test_days} days for a past check · {config.horizon_days} days ahead</p></div><button className="primary full" disabled={!selected.length || busy || config.test_days >= config.analysis_days} onClick={start}><Activity size={16} />{busy ? 'Starting…' : 'Start trend review'}</button><p className="small-note">The first run may take longer while search history is gathered. Keep the app open and check Past runs for progress.</p></section></div></>
}

function RunHistory({ runs, setPage }) {
  const { setNotice } = useAuth()
  return <><Header eyebrow="YOUR ACTIVITY" title="Past runs" sub="Check progress and open reports from earlier trend reviews." action={<button className="primary" onClick={() => setPage('New forecast')}><Plus size={16} /> Start another run</button>} /><section className="panel history-panel">{runs.length ? <div className="table-wrap"><table><thead><tr><th>Run</th><th>Started</th><th>Industry</th><th>Trends</th><th>Periods</th><th>Status</th><th>Downloads</th></tr></thead><tbody>{runs.map(run => <tr key={run.id}><td><b>#{run.id}</b></td><td>{new Date(run.created_at).toLocaleString()}</td><td>{run.industry}</td><td>{run.keyword_snapshot.length}</td><td>{run.analysis_days} days history / {run.test_days} day check / {run.horizon_days} days ahead</td><td><span className={`status ${run.status}`}>{statusLabel(run.status)}</span></td><td>{run.status === 'completed' || run.status === 'partially_completed' ? <DownloadLinks run={run} setNotice={setNotice} /> : 'Available when ready'}</td></tr>)}</tbody></table></div> : <Empty title="No past runs" body="Start a trend review to see it here." action={<button className="secondary" onClick={() => setPage('New forecast')}>Start a run</button>} />}</section></>
}

function DownloadLinks({ run, setNotice }) {
  return <span className="download-links"><button onClick={() => download(run.id, 'pdf', setNotice)}>PDF report</button><button onClick={() => download(run.id, 'csv', setNotice)}>CSV table</button></span>
}
async function download(id, format, setNotice) {
  try {
    const response = await fetch(`${API}/forecast-runs/${id}/reports/${format}`, { headers: { Authorization: `Bearer ${localStorage.getItem('ts-token')}` } })
    if (!response.ok) throw new Error('The download is not ready. Please try again.')
    const blob = await response.blob(); const url = URL.createObjectURL(blob); const anchor = document.createElement('a')
    anchor.href = url; anchor.download = `trendsense-run-${id}.${format}`; anchor.click(); URL.revokeObjectURL(url)
  } catch (err) { setNotice(err.message) }
}

function Reports({ runs }) {
  const { setNotice } = useAuth()
  return <><Header eyebrow="YOUR DOWNLOADS" title="Reports" sub="Save a readable report or a spreadsheet of results from a completed run." /><section className="panel history-panel">{runs.length ? <div className="table-wrap"><table><thead><tr><th>Run</th><th>Created</th><th>Report</th><th>Status</th><th>Download</th></tr></thead><tbody>{runs.map(run => <tr key={run.id}><td><b>#{run.id}</b></td><td>{new Date(run.created_at).toLocaleDateString()}</td><td>Trend review</td><td><span className={`status ${run.status}`}>{statusLabel(run.status)}</span></td><td>{run.status === 'completed' || run.status === 'partially_completed' ? <DownloadLinks run={run} setNotice={setNotice} /> : 'Available when ready'}</td></tr>)}</tbody></table></div> : <Empty title="No reports yet" body="Once a trend review is ready, you can download its report here." />}</section><p className="small-note">The report explains the expected movement, current stage, available evidence, and suggested next step. Search interest is not sales.</p></>
}

function ProfileSettings() {
  const { user, setUser, setNotice, logout } = useAuth()
  const [profile, setProfile] = useState({ name: user.name, industry: user.industry })
  const [passwords, setPasswords] = useState({ current_password: '', new_password: '' })
  const [busy, setBusy] = useState(false)
  async function saveProfile(event) {
    event.preventDefault(); setBusy(true)
    try { const updated = await request('/auth/profile', { method: 'PATCH', body: JSON.stringify(profile) }); setUser(updated); localStorage.setItem('ts-user', JSON.stringify(updated)); setNotice('Your profile has been updated.') }
    catch (err) { setNotice(err.message) } finally { setBusy(false) }
  }
  async function changePassword(event) {
    event.preventDefault(); setBusy(true)
    try { await request('/auth/change-password', { method: 'POST', body: JSON.stringify(passwords) }); alert('Password updated. Please sign in again with your new password.'); await logout() }
    catch (err) { setNotice(err.message) } finally { setBusy(false) }
  }
  return <><Header eyebrow="YOUR ACCOUNT" title="Profile & settings" sub="Update your name, industry, and sign-in password." /><div className="settings-grid"><section className="panel settings-card"><h3>Profile details</h3><p className="muted">Your email is used to sign in and cannot be changed here.</p><form onSubmit={saveProfile}><label>Name<input required maxLength="120" value={profile.name} onChange={e => setProfile({ ...profile, name: e.target.value })} /></label><label>Email<input value={user.email} disabled /></label><label>Industry<select value={profile.industry} onChange={e => setProfile({ ...profile, industry: e.target.value })}><option>Fashion</option><option>Beauty</option></select></label><button className="primary" disabled={busy}>Save profile</button></form></section><section className="panel settings-card"><h3>Change password</h3><p className="muted">Choose a new password with at least 10 characters.</p><form onSubmit={changePassword}><label>Current password<input required type="password" value={passwords.current_password} onChange={e => setPasswords({ ...passwords, current_password: e.target.value })} /></label><label>New password<input required type="password" minLength="10" value={passwords.new_password} onChange={e => setPasswords({ ...passwords, new_password: e.target.value })} /></label><button className="primary" disabled={busy}>Update password</button></form></section></div></>
}

createRoot(document.getElementById('root')).render(<App />)
