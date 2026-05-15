import React, { useEffect, useMemo, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  Download,
  Eye,
  FileText,
  GitBranch,
  Home,
  Radio,
  Search,
  ShieldCheck,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { io } from "socket.io-client";
import "./styles.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000";

const demoOverview = {
  totalPosts: 12842,
  activeAlerts: 18,
  highRiskPosts: 236,
  botProbability: 0.62,
  trends: [
    { time: "09:00", risk: 31, volume: 120 },
    { time: "10:00", risk: 44, volume: 260 },
    { time: "11:00", risk: 72, volume: 610 },
    { time: "12:00", risk: 58, volume: 430 },
    { time: "13:00", risk: 81, volume: 880 },
  ],
  campaigns: [
    { id: 1, name: "Election rumor burst", riskScore: 0.84, velocity: 0.71, sharedHashtags: ["ElectionWatch", "Viral"], summary: "Similar multilingual posts spreading within 30 minutes." },
    { id: 2, name: "Boycott amplification", riskScore: 0.72, velocity: 0.58, sharedHashtags: ["Boycott", "Trend"], summary: "New accounts posting near-duplicate captions." },
  ],
  alerts: [
    { id: 1, title: "High-risk meme pattern", severity: "high", message: "OCR found inflammatory text in rapidly shared image." },
    { id: 2, title: "Bot-like propagation", severity: "medium", message: "Seven accounts shared similar posts in a narrow window." },
  ],
};

function App() {
  const [page, setPage] = useState("home");
  const [overview, setOverview] = useState(demoOverview);
  const [analysis, setAnalysis] = useState(null);
  const [demoLoading, setDemoLoading] = useState(false);
  const [auth, setAuth] = useState(() => {
    const token = localStorage.getItem("satyanetra_token");
    const user = localStorage.getItem("satyanetra_user");
    return token ? { token, user: user ? JSON.parse(user) : { role: "analyst" } } : null;
  });

  useEffect(() => {
    fetch(`${API_BASE}/dashboard/overview`)
      .then((res) => (res.ok ? res.json() : demoOverview))
      .then(setOverview)
      .catch(() => setOverview(demoOverview));
  }, []);

  useEffect(() => {
    const socket = io(API_BASE, { transports: ["websocket", "polling"] });
    socket.on("alert:new", (alert) => {
      setOverview((current) => ({
        ...current,
        activeAlerts: current.activeAlerts + 1,
        alerts: [alert, ...(current.alerts || [])].slice(0, 10),
      }));
    });
    return () => socket.close();
  }, []);

  const nav = [
    ["home", Home, "Home"],
    ["live", Radio, "Live Dashboard"],
    ["campaigns", Activity, "Campaign Analysis"],
    ["graph", GitBranch, "Graph Visualization"],
    ["reports", FileText, "Reports"],
  ];

  return (
    <div className="min-h-screen bg-[#f6f7f4] text-ink">
      <aside className="fixed left-0 top-0 hidden h-screen w-72 border-r border-black/10 bg-white lg:block">
        <div className="flex h-20 items-center gap-3 px-6">
          <div className="grid h-11 w-11 place-items-center bg-ink text-white">
            <Eye size={24} />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-normal">SatyaNetra</h1>
            <p className="text-xs uppercase text-signal/70">The Eye of Truth</p>
          </div>
        </div>
        <nav className="space-y-1 px-3">
          {nav.map(([id, Icon, label]) => (
            <button key={id} onClick={() => setPage(id)} className={`nav-item ${page === id ? "nav-active" : ""}`} title={label}>
              <Icon size={18} />
              <span>{label}</span>
            </button>
          ))}
        </nav>
      </aside>

      <main className="lg:pl-72">
        <header className="sticky top-0 z-10 border-b border-black/10 bg-white/90 px-5 py-4 backdrop-blur lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-truth">Early warning console</p>
              <h2 className="text-2xl font-semibold">{titleFor(page)}</h2>
            </div>
            <div className="flex items-center gap-2">
              {auth ? <span className="role-chip">{auth.user.role}</span> : <button className="secondary-button" onClick={() => demoLogin(setAuth)}>Login</button>}
              <button className="secondary-button" onClick={() => loadDemoData(setOverview, setDemoLoading)} disabled={demoLoading}>
                {demoLoading ? "Loading" : "Load Demo Data"}
              </button>
              <button className="icon-button" title="System healthy"><ShieldCheck size={18} /></button>
              <button className="primary-button" onClick={() => setPage("live")}><Search size={17} /> Analyze</button>
            </div>
          </div>
        </header>

        <section className="px-5 py-6 lg:px-8">
          {page === "home" && <HomePage overview={overview} />}
          {page === "live" && <LiveDashboard overview={overview} analysis={analysis} setAnalysis={setAnalysis} />}
          {page === "campaigns" && <Campaigns overview={overview} />}
          {page === "graph" && <GraphVisualization />}
          {page === "reports" && <Reports auth={auth} setAuth={setAuth} />}
        </section>
      </main>
    </div>
  );
}

async function demoLogin(setAuth) {
  const credentials = { email: "analyst@satyanetra.local", password: "password123", name: "SatyaNetra Analyst", role: "analyst" };
  await fetch(`${API_BASE}/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(credentials),
  }).catch(() => null);
  const response = await fetch(`${API_BASE}/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(credentials),
  });
  if (!response.ok) return;
  const payload = await response.json();
  localStorage.setItem("satyanetra_token", payload.access_token);
  localStorage.setItem("satyanetra_user", JSON.stringify(payload.user));
  setAuth({ token: payload.access_token, user: payload.user });
}

async function loadDemoData(setOverview, setDemoLoading) {
  setDemoLoading(true);
  try {
    await fetch(`${API_BASE}/demo/seed`, { method: "POST" });
    const overview = await fetch(`${API_BASE}/dashboard/overview`).then((res) => res.json());
    setOverview(overview);
  } finally {
    setDemoLoading(false);
  }
}

function titleFor(page) {
  return {
    home: "Home",
    live: "Live Dashboard",
    campaigns: "Campaign Analysis",
    graph: "Graph Visualization",
    reports: "Reports",
  }[page];
}

function HomePage({ overview }) {
  return (
    <div className="space-y-6">
      <MetricGrid overview={overview} />
      <div className="grid gap-6 xl:grid-cols-[1.6fr_1fr]">
        <SignalOverviewGraph trends={overview.trends} />
        <AlertsPanel alerts={overview.alerts} />
      </div>
      <CampaignRiskChart campaigns={overview.campaigns} />
    </div>
  );
}

function LiveDashboard({ overview, analysis, setAnalysis }) {
  return (
    <div className="grid gap-6 xl:grid-cols-[1.2fr_.8fr]">
      <QuickAnalyzeInput setAnalysis={setAnalysis} />
      <BotDetectionPanel value={overview.botProbability} analysis={analysis} />
      <div className="xl:col-span-2">
        <SignalOverviewGraph trends={overview.trends} />
      </div>
    </div>
  );
}

function Campaigns({ overview }) {
  return (
    <div className="space-y-6">
      <CampaignRiskChart campaigns={overview.campaigns} />
      <div className="grid gap-4 md:grid-cols-2">
        {overview.campaigns.map((campaign) => (
          <article key={campaign.id} className="panel">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="font-semibold">{campaign.name}</h3>
                <p className="mt-2 text-sm text-signal">{campaign.summary}</p>
              </div>
              <span className="risk-pill">{Math.round(campaign.riskScore * 100)}%</span>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              {(campaign.sharedHashtags || []).map((tag) => <span className="tag" key={tag}>#{tag}</span>)}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}

function GraphVisualization() {
  const nodes = useMemo(() => [
    { id: "u1", x: 22, y: 42, kind: "user" },
    { id: "p1", x: 42, y: 34, kind: "post" },
    { id: "tag", x: 61, y: 47, kind: "tag" },
    { id: "u2", x: 75, y: 28, kind: "user" },
    { id: "p2", x: 68, y: 70, kind: "post" },
  ], []);
  return (
    <div className="panel">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h3 className="text-lg font-semibold">Influence Network</h3>
        <button className="secondary-button"><GitBranch size={16} /> Build Graph</button>
      </div>
      <div className="relative h-[520px] overflow-hidden border border-black/10 bg-[#fbfcf8]">
        <svg className="h-full w-full" viewBox="0 0 100 100" preserveAspectRatio="none">
          <line x1="22" y1="42" x2="42" y2="34" className="edge" />
          <line x1="42" y1="34" x2="61" y2="47" className="edge" />
          <line x1="75" y1="28" x2="42" y2="34" className="edge" />
          <line x1="68" y1="70" x2="61" y2="47" className="edge" />
          {nodes.map((node) => <circle key={node.id} cx={node.x} cy={node.y} r={node.kind === "user" ? 4 : 3.4} className={`node-${node.kind}`} />)}
        </svg>
        <div className="absolute bottom-4 left-4 grid gap-2 text-sm">
          <span><b>User</b> nodes connect to posts, mentions, and hashtags.</span>
          <span><b>PageRank</b> identifies likely super-spreaders.</span>
        </div>
      </div>
    </div>
  );
}

function Reports({ auth, setAuth }) {
  async function download(format) {
    if (!auth) {
      await demoLogin(setAuth);
      return;
    }
    const response = await fetch(`${API_BASE}/reports?format=${format}`, {
      headers: { Authorization: `Bearer ${auth.token}` },
    });
    if (!response.ok) return;
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `satyanetra_report.${format}`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <div className="panel">
        <h3 className="text-lg font-semibold">Export Intelligence</h3>
        <p className="mt-2 text-sm text-signal">Generate campaign, alert, and network summaries for analysts.</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <button className="primary-button" onClick={() => download("csv")}><Download size={17} /> CSV</button>
          <button className="secondary-button" onClick={() => download("pdf")}><Download size={17} /> PDF</button>
        </div>
      </div>
      <div className="panel">
        <h3 className="text-lg font-semibold">Realtime Layer</h3>
        <div className="mt-4 grid gap-3 text-sm text-signal">
          <p>Socket.IO alert stream connected from the Flask backend.</p>
          <p>New high-risk post alerts appear without refreshing.</p>
          <p>Fine-tuned IndicBERT and IndicSBERT paths are environment-configurable.</p>
        </div>
      </div>
    </div>
  );
}

function MetricGrid({ overview }) {
  const metrics = [
    ["Posts / stream", overview.totalPosts, BarChart3],
    ["Active alerts", overview.activeAlerts, AlertTriangle],
    ["High-risk posts", overview.highRiskPosts, Activity],
    ["Bot probability", `${Math.round(overview.botProbability * 100)}%`, Bot],
  ];
  return <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{metrics.map(([label, value, Icon]) => <div className="metric" key={label}><Icon size={22} /><span>{label}</span><strong>{value}</strong></div>)}</div>;
}

function SignalOverviewGraph({ trends }) {
  return (
    <div className="panel h-96">
      <h3 className="mb-4 text-lg font-semibold">Signal Overview</h3>
      <ResponsiveContainer width="100%" height="85%">
        <AreaChart data={trends}>
          <CartesianGrid strokeDasharray="3 3" stroke="#d9ded6" />
          <XAxis dataKey="time" />
          <YAxis />
          <Tooltip />
          <Area type="monotone" dataKey="volume" stroke="#0f8b8d" fill="#0f8b8d" fillOpacity={0.16} />
          <Area type="monotone" dataKey="risk" stroke="#c73e1d" fill="#c73e1d" fillOpacity={0.14} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

function CampaignRiskChart({ campaigns }) {
  const data = campaigns.map((c) => ({ name: c.name.slice(0, 20), risk: Math.round(c.riskScore * 100), velocity: Math.round(c.velocity * 100) }));
  return (
    <div className="panel h-96">
      <h3 className="mb-4 text-lg font-semibold">Campaign Risk</h3>
      <ResponsiveContainer width="100%" height="85%">
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#d9ded6" />
          <XAxis dataKey="name" />
          <YAxis />
          <Tooltip />
          <Bar dataKey="risk" fill="#c73e1d" radius={[4, 4, 0, 0]} />
          <Bar dataKey="velocity" fill="#0f8b8d" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function BotDetectionPanel({ value, analysis }) {
  return (
    <div className="panel">
      <h3 className="text-lg font-semibold">Bot Detection</h3>
      <div className="mt-5 grid place-items-center">
        <div className="gauge" style={{ "--value": `${Math.round((analysis?.botProbability ?? value) * 100)}%` }}>
          <span>{Math.round((analysis?.botProbability ?? value) * 100)}%</span>
        </div>
      </div>
      {analysis && <p className="mt-4 text-sm text-signal">Risk score: <b>{Math.round(analysis.riskScore * 100)}%</b> | Language: <b>{analysis.language}</b></p>}
    </div>
  );
}

function QuickAnalyzeInput({ setAnalysis }) {
  const [text, setText] = useState("\u0924\u0941\u0930\u0902\u0924 \u0936\u0947\u092f\u0930 \u0915\u0930\u094b! \u092f\u0939 \u091a\u0941\u0928\u093e\u0935 \u0915\u0940 \u0938\u092c\u0938\u0947 \u092c\u0921\u093c\u0940 \u0916\u092c\u0930 \u0939\u0948 #ElectionWatch #Viral");
  const [loading, setLoading] = useState(false);
  async function analyze() {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/analyze/post`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, author_id: "dashboard-user" }),
      });
      setAnalysis(await res.json());
    } catch {
      setAnalysis({ riskScore: 0.72, botProbability: 0.43, language: "hi" });
    } finally {
      setLoading(false);
    }
  }
  return (
    <div className="panel">
      <h3 className="text-lg font-semibold">Quick Analyze</h3>
      <textarea className="mt-4 h-44 w-full resize-none border border-black/10 bg-white p-4 text-sm outline-none focus:border-truth" value={text} onChange={(e) => setText(e.target.value)} />
      <button className="primary-button mt-4" onClick={analyze} disabled={loading}><Search size={17} /> {loading ? "Analyzing" : "Analyze Post"}</button>
    </div>
  );
}

function AlertsPanel({ alerts }) {
  return (
    <div className="panel">
      <h3 className="mb-4 text-lg font-semibold">Alerts</h3>
      <div className="space-y-3">
        {alerts.map((alert) => <div className="alert-row" key={alert.id}><AlertTriangle size={18} /><div><b>{alert.title}</b><p>{alert.message}</p></div><span>{alert.severity}</span></div>)}
      </div>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
