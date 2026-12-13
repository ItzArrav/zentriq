import {
  Activity,
  Brain,
  CircleAlert,
  Download,
  FileSpreadsheet,
  FileText,
  GitBranch,
  LayoutDashboard,
  ListChecks,
  Play,
  Settings2,
  ShieldCheck,
} from 'lucide-react'
import type { ReactNode } from 'react'
import { Badge } from './kit/controls/Badge'
import { Button } from './kit/controls/Button'
import { Tabs } from './kit/controls/Tabs'
import { Collapse } from './kit/motion/Collapse'
import { Count } from './kit/motion/Count'
import { Stage, type Act } from './kit/stage'
import { Bar, Window } from './kit/window'
import './console.css'

type Status = 'PASS' | 'FAIL' | 'RUNNING' | 'BLOCKED'
type CaseRow = {
  id: string
  pri: 'P0' | 'P1' | 'P2' | 'P3'
  cat: string
  title: string
  status: Status
  locator: string
  actual: string
}

const CASES: CaseRow[] = [
  {
    id: 'TC-001',
    pri: 'P0',
    cat: 'Smoke',
    title: 'Load the staging URL and verify the shell',
    status: 'PASS',
    locator: 'none: —',
    actual: 'Loaded the page shell',
  },
  {
    id: 'TC-002',
    pri: 'P0',
    cat: 'Accessibility',
    title: 'Check accessible names and the H1',
    status: 'FAIL',
    locator: 'none: —',
    actual: 'AssertionError: no H1 element',
  },
  {
    id: 'TC-003',
    pri: 'P1',
    cat: 'Validation',
    title: 'Submit the login form empty',
    status: 'FAIL',
    locator: 'test_id: login-button',
    actual: 'TargetNotFound: login-button',
  },
  {
    id: 'TC-004',
    pri: 'P3',
    cat: 'Responsive',
    title: 'Re-check the page at 390×844',
    status: 'PASS',
    locator: 'none: —',
    actual: 'No horizontal overflow',
  },
]

const PHASES = ['crawl', 'recall', 'plan', 'execute', 'heal', 'report']
const TOKENS = [0, 1120, 2240, 3360, 4471]

type S = {
  visible: number
  done: number
  running: boolean
  completed: boolean
  selected: string | null
  artifacts: boolean
  tab: number
  phase: number
  tokens: number
}

const initial: S = {
  visible: 4,
  done: 4,
  running: false,
  completed: true,
  selected: 'TC-002',
  artifacts: true,
  tab: 0,
  phase: 6,
  tokens: 4471,
}

const POSTER = initial

async function script(a: Act<S>) {
  await a.wait(1200)

  await a.move('run')
  await a.wait(300)
  await a.click()
  await a.set({ visible: 0, done: 0, running: true, completed: false, selected: null, artifacts: false, tab: 0, phase: 0, tokens: 0 })
  await a.wait(450)

  for (const phase of [1, 2, 3, 4]) {
    await a.set({ phase })
    await a.wait(phase === 1 ? 720 : 520)
  }

  for (let i = 1; i <= CASES.length; i++) {
    await a.set({ visible: i })
    await a.wait(460)
    await a.set({ done: i, tokens: TOKENS[i] })
    await a.wait(260)
  }

  await a.set({ phase: 5 })
  await a.wait(360)
  await a.set({ phase: 6, running: false, completed: true, artifacts: true, tokens: TOKENS[4] })
  await a.wait(760)

  await a.move('case-tc002')
  await a.wait(320)
  await a.click()
  await a.set({ selected: 'TC-002' })
  await a.wait(1100)

  await a.move('rest')
  await a.wait(2500)
}

export function ZentriqConsole() {
  return (
    <Stage<S>
      width={900}
      height={600}
      compact={{ below: 620, width: 358, height: 280 }}
      theme="dark"
      initial={initial}
      poster={POSTER}
      script={script}
      cursor={{
        at: {
          wide: { at: 'rest', x: 0.64, y: 0.52 },
          compact: { at: 'rest', x: 0.5, y: 0.5 },
        },
        style: 'arrow',
        ripple: true,
        idle: false,
      }}
      className="zq"
      tokens={{
        '--ss-font': '"Geist", ui-sans-serif, system-ui, sans-serif',
        '--ss-mono': '"Geist Mono", ui-monospace, SFMono-Regular, monospace',
        '--ss-accent': '#E4F87A',
        '--ss-accent-soft': 'rgba(228, 248, 122, 0.14)',
        '--ss-canvas': '#0A0A0A',
        '--ss-surface': '#141414',
        '--ss-chrome': '#0F0F0F',
        '--ss-raised': '#1B1B1B',
        '--ss-line': '#2A2A2A',
        '--ss-line-faint': '#222222',
        '--ss-text': '#8A8A85',
        '--ss-text-strong': '#F2F2ED',
        '--ss-text-faint': '#5F5F5A',
        '--ss-ink-1': 'rgba(255,255,255,0.045)',
        '--ss-ink-2': 'rgba(255,255,255,0.075)',
        '--ss-ink-3': 'rgba(255,255,255,0.115)',
        '--ss-ink-4': 'rgba(255,255,255,0.2)',
        '--ss-ink-5': 'rgba(255,255,255,0.32)',
      }}
    >
      {(s, _rect, layout) =>
        layout === 'compact' ? <CompactConsole s={s} /> : <WideConsole s={s} />
      }
    </Stage>
  )
}

function visibleCases(s: S) {
  return CASES.slice(0, s.visible)
}

function counts(s: S) {
  const done = CASES.slice(0, s.done)
  return {
    pass: done.filter((c) => c.status === 'PASS').length,
    fail: done.filter((c) => c.status === 'FAIL').length,
    blocked: done.filter((c) => c.status === 'BLOCKED').length,
  }
}

function statusFor(s: S, i: number): Status {
  if (i < s.done) return CASES[i].status
  return 'RUNNING'
}

function phaseState(s: S, i: number) {
  if (s.completed || s.phase > i + 1) return 'done'
  if (s.phase === i + 1) return 'active'
  return 'idle'
}

function RunButton({ s }: { s: S }) {
  return (
    <Button
      variant="primary"
      size="small"
      icon={s.running ? <Activity size={10} /> : <Play size={10} />}
      data-target="run"
      className="zq-run"
      data-running={s.running || undefined}
    >
      {s.running ? 'Running…' : 'Run audit'}
    </Button>
  )
}

function WideConsole({ s }: { s: S }) {
  const c = counts(s)
  const selected = CASES.find((x) => x.id === s.selected) || null
  return (
    <Window
      url={<span className="zq-address"><ShieldCheck size={11} />zentriq.duckdns.org/app</span>}
      sidebar={<Sidebar />}
      sidebarWidth={208}
      toolbar={<RunButton s={s} />}
      className="zq-win"
      body={{ className: 'zq-body' }}
    >
      <div className="zq-main">
        <header className="zq-head">
          <div>
            <div className="zq-eyebrow">Workspace</div>
            <h1 className="zq-title">Results</h1>
          </div>
          <div className="zq-head-right">
            <Badge tone={s.completed ? 'success' : 'accent'} dot>
              {s.completed ? 'COMPLETED' : 'RUNNING'}
            </Badge>
            <span className="zq-run-id">RUN 3C44DD08</span>
          </div>
        </header>

        <Phases s={s} />

        <div className="zq-summary">
          <div className="zq-target">
            <span className="zq-label">TARGET</span>
            <span className="zq-target-url">zentriq.duckdns.org/terms</span>
          </div>
          <Stat label="CASES" value={String(visibleCases(s).length)} />
          <Stat label="PASS" value={String(c.pass)} tone="pass" />
          <Stat label="FAIL" value={String(c.fail)} tone="fail" />
          <Stat label="BLOCKED" value={String(c.blocked)} />
          <Stat label="TOKENS" value={<Count value={s.tokens} />} />
          <Stat label="COST" value="$0.0010" />
        </div>

        <div className="zq-grid">
          <Matrix s={s} />
          <Inspector s={s} selected={selected} />
        </div>
        <span className="zq-rest" data-target="rest" />
      </div>
    </Window>
  )
}

function CompactConsole({ s }: { s: S }) {
  const c = counts(s)
  const selected = CASES.find((x) => x.id === s.selected) || null
  const shown = selected || CASES[1]
  return (
    <Window
      url={<span className="zq-address"><ShieldCheck size={10} />zentriq.duckdns.org</span>}
      toolbar={<RunButton s={s} />}
      className="zq-win zq-win--compact"
      body={{ className: 'zq-body zq-body--compact' }}
    >
      <div className="zq-c-main">
        <header className="zq-c-head">
          <div>
            <div className="zq-eyebrow">Workspace</div>
            <h1 className="zq-title">Results</h1>
          </div>
          <Badge tone={s.completed ? 'success' : 'accent'} dot>
            {s.completed ? 'DONE' : 'RUN'}
          </Badge>
        </header>

        <div className="zq-c-summary">
          <span className="zq-c-target">zentriq.duckdns.org/terms</span>
          <span className="zq-c-counts">
            <b>{c.pass}</b> pass <b data-fail>{c.fail}</b> fail
          </span>
        </div>
        <div className="zq-c-progress"><span style={{ width: `${(s.done / CASES.length) * 100}%` }} /></div>

        <div className="zq-c-list">
          {Array.from({ length: 4 }, (_, i) => {
            const row = visibleCases(s)[i]
            if (row) {
              return (
                <div
                  key={row.id}
                  className="zq-c-row"
                  data-target={row.id === 'TC-002' ? 'case-tc002' : undefined}
                  data-selected={s.selected === row.id || undefined}
                >
                  <span className="zq-c-id">{row.id}</span>
                  <span className="zq-c-title">{row.title}</span>
                  <StatusBadge status={statusFor(s, i)} />
                </div>
              )
            }
            return (
              <div key={`f-${i}`} className="zq-c-row zq-c-row--filler">
                <Bar w={32} h={6} tone={i < 2 ? 2 : 1} />
                <Bar w={i % 2 ? 146 : 176} h={6} tone={i < 2 ? 2 : 1} />
                <Bar w={48} h={14} r={7} tone={1} />
              </div>
            )
          })}
        </div>

        <div className="zq-c-sheet" data-open={selected ? 'true' : 'false'}>
          <div className="zq-c-sheet-head">
            <span className="zq-c-insp-id">{shown.id} · {shown.pri} · {shown.cat}</span>
            <StatusBadge status={shown.status} />
          </div>
          <div className="zq-c-insp-title">{shown.title}</div>
          <div className="zq-c-insp-actual">{shown.actual}</div>
        </div>
        <span className="zq-rest" data-target="rest" />
      </div>
    </Window>
  )
}

function Sidebar() {
  const nav = [
    ['Overview', LayoutDashboard, false],
    ['Results', ListChecks, true],
    ['Pull requests', GitBranch, false],
    ['Configs', Settings2, false],
    ['Memory', Brain, false],
  ] as const
  return (
    <div className="zq-side">
      <div className="zq-brand">
        <span className="zq-logo">Z</span>
        <span className="zq-wordmark">zentriq</span>
      </div>
      <div className="zq-ws">
        <span className="zq-ws-label">WORKSPACE</span>
        <span className="zq-ws-name">Zentriq Demo</span>
        <span className="zq-ws-plan">PRO · 14/30 AUDITS</span>
      </div>
      <nav className="zq-nav">
        {nav.map(([label, Icon, active]) => (
          <span key={label} className="zq-nav-item" data-active={active || undefined}>
            <Icon size={13} strokeWidth={1.7} />
            {label}
          </span>
        ))}
      </nav>
      <div className="zq-pipeline">
        <span className="zq-label">PIPELINE</span>
        <p>crawl → recall → plan → execute → heal → report</p>
      </div>
      <div className="zq-side-foot">
        <div className="zq-usage-row"><span>USAGE</span><span>14/30</span></div>
        <div className="zq-usage-bar"><span /></div>
      </div>
    </div>
  )
}

function Phases({ s, compact }: { s: S; compact?: boolean }) {
  return (
    <div className="zq-phases" data-compact={compact || undefined}>
      {PHASES.map((p, i) => (
        <span key={p} className="zq-phase" data-state={phaseState(s, i)}>
          <i />
          {p}
        </span>
      ))}
      <span className="zq-phase-spacer" />
      <span className="zq-progress">{s.done}/{CASES.length}</span>
    </div>
  )
}

function Stat({ label, value, tone }: { label: string; value: ReactNode; tone?: 'pass' | 'fail' }) {
  return (
    <div className="zq-stat" data-tone={tone} data-k={label}>
      <span className="zq-label">{label}</span>
      <b>{value}</b>
    </div>
  )
}

function StatusBadge({ status }: { status: Status }) {
  const tone = status === 'PASS' ? 'success' : status === 'FAIL' ? 'danger' : status === 'RUNNING' ? 'warning' : 'neutral'
  return <Badge tone={tone} dot className="zq-status">{status === 'RUNNING' ? 'RUN' : status}</Badge>
}

function Matrix({ s }: { s: S }) {
  const rows = visibleCases(s)
  return (
    <div className="zq-matrix">
      <div className="zq-matrix-head">
        <span className="zq-matrix-title">Test matrix</span>
        <span className="zq-run-chip">3c44dd08</span>
        <span className="zq-filters">
          <span data-on>All</span><span>Pass</span><span>Fail</span><span>Blocked</span>
        </span>
        <span className="zq-filter">filter…</span>
      </div>
      <div className="zq-table">
        <div className="zq-tr zq-th">
          <span>ID</span><span>PRI</span><span>CATEGORY</span><span>TEST CASE</span><span>STATUS</span>
        </div>
        {Array.from({ length: 8 }, (_, i) => {
          const row = rows[i]
          if (row) {
            return (
              <div
                key={row.id}
                className="zq-tr"
                data-target={row.id === 'TC-002' ? 'case-tc002' : undefined}
                data-selected={s.selected === row.id || undefined}
              >
                <span className="zq-td-id">{row.id}</span>
                <span className="zq-td-pri" data-pri={row.pri}>{row.pri}</span>
                <span className="zq-td-cat">{row.cat}</span>
                <span className="zq-td-title">{row.title}</span>
                <span><StatusBadge status={statusFor(s, i)} /></span>
              </div>
            )
          }
          return (
            <div key={`f-${i}`} className="zq-tr zq-tr--filler">
              <Bar w={34} h={6} tone={i < 5 ? 2 : 1} />
              <Bar w={22} h={6} tone={i < 5 ? 2 : 1} />
              <Bar w={62} h={6} tone={i < 5 ? 2 : 1} />
              <Bar w={i % 2 ? 150 : 184} h={6} tone={i < 5 ? 2 : 1} />
              <Bar w={48} h={14} r={7} tone={1} />
            </div>
          )
        })}
      </div>
    </div>
  )
}

function Inspector({ s, selected }: { s: S; selected: CaseRow | null }) {
  const shown = selected || CASES[1]
  return (
    <div className="zq-inspector">
      <div className="zq-insp-head">
        <Tabs items={['Inspector', 'Live log']} value={s.tab} targets={['tab-inspector', 'tab-log']} />
        {selected && <Badge tone={selected.status === 'FAIL' ? 'danger' : 'success'} dot>{selected.status}</Badge>}
      </div>
      {s.tab === 0 ? (
        <>
          <div className="zq-insp-body" data-active={selected ? 'true' : 'false'}>
            <div className="zq-insp-case">
              <span className="zq-insp-id">{shown.id} · guest</span>
              <span className="zq-insp-title">{shown.title}</span>
            </div>
            <div className="zq-chips">
              <span>{shown.pri}</span><span>{shown.cat}</span><span>Accessibility</span>
            </div>
            <div className="zq-field-row">
              <InspectorField label="ACTION" value="accessibility_check" mono />
              <InspectorField label="LOCATOR" value="none: —" mono />
            </div>
            <InspectorField label="EXPECTED" value="All inputs have accessible names and the page exposes an H1." wrap />
            <InspectorField label="ACTUAL" value="AssertionError: Accessibility findings: no H1 element | healer: no grounded alternative locator found" wrap danger />
            <div className="zq-steps">
              <span className="zq-label">STEPS</span>
              <span>1 Check accessible names · 2 Assert H1</span>
            </div>
            <div className="zq-shot">
              <div className="zq-shot-bar"><i /><i /><i /><em>saucedemo.com</em></div>
              <div className="zq-shot-page">
                <div className="zq-shot-mark">Swag Labs</div>
                <div className="zq-shot-field">Username</div>
                <div className="zq-shot-field">Password</div>
                <div className="zq-shot-btn">Login</div>
                <div className="zq-shot-note">no &lt;h1&gt; found</div>
              </div>
            </div>
            <Collapse open={s.artifacts} reveal="drop">
              <div className="zq-artifacts">
                <Button variant="secondary" size="small" icon={<FileSpreadsheet size={11} />}>Excel</Button>
                <Button variant="secondary" size="small" icon={<Download size={11} />}>Bundle</Button>
                <Button variant="secondary" size="small" icon={<FileText size={11} />}>Plan</Button>
              </div>
            </Collapse>
          </div>
          {!selected && (
            <div className="zq-insp-empty">
              <CircleAlert size={16} />
              <span>{s.running ? 'Executing the matrix…' : 'Select a case to inspect.'}</span>
            </div>
          )}
        </>
      ) : (
        <div className="zq-log">
          <div><span>[crawl]</span> 38 elements · 0 console errors</div>
          <div><span>[recall]</span> 12 memories · 3 relevant</div>
          <div><span>[plan]</span> 4 cases · P0–P3</div>
          <div><span>[execute]</span> TC-001 <b data-ok>PASS</b></div>
          <div><span>[execute]</span> TC-002 <b data-bad>FAIL</b></div>
          <div><span>[heal]</span> no grounded alternative locator</div>
          <div><span>[report]</span> workbook + suite + gate</div>
          <div className="zq-log-caret">█</div>
        </div>
      )}
    </div>
  )
}

function InspectorField({ label, value, mono, wrap, danger }: { label: string; value: string; mono?: boolean; wrap?: boolean; danger?: boolean }) {
  return (
    <div className="zq-field">
      <div className="zq-label">{label}</div>
      <div className="zq-field-value" data-mono={mono || undefined} data-wrap={wrap || undefined} data-danger={danger || undefined}>{value}</div>
    </div>
  )
}
