import { FormEvent, useEffect, useRef, useState, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../api/client";
import { useAuth } from "../stores/authStore";
import Disclaimer from "../components/Disclaimer";

type SubjectResource = { title: string; url: string };
type Subject = { name: string; icon: string; description: string; resources: SubjectResource[] };
type TodoItem = {
  id: string; title: string; completed: boolean;
  source: string; category: string; time_slot: string | null;
};
type Dashboard = {
  mood_score: number | null;
  mood_trend: number[];
  stress_level: number | null;
  patterns: string[];
  activities: { name: string; description: string }[];
  risk_flag: boolean;
  risk_message?: string;
  subjects: Subject[];
  todos: TodoItem[];
};

type ChatMsg = { role: "user" | "assistant"; content: string };

const SUBJECT_ICONS: Record<string, string> = {
  atom: "⚛️", flask: "🧪", calculator: "🧮", book: "📚",
  brain: "🧠", globe: "🌍", pen: "✍️", code: "💻",
};

const CATEGORY_EMOJI: Record<string, string> = {
  study: "📖", wellness: "🧘", break: "☕", other: "📌",
};

const moodColors = ["#ef4444", "#f59e0b", "#eab308", "#22c55e", "#10b981"];
const moodEmojis = ["😞", "😟", "😐", "🙂", "😊"];
const moodLabels = ["Low", "Below avg", "Okay", "Good", "Great"];

function getMoodIdx(score: number) {
  return Math.min(Math.max(Math.round(score) - 1, 0), 4);
}

export default function DashboardPage() {
  const { id } = useParams<{ id: string }>();
  const { logout } = useAuth();
  const [dash, setDash] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);

  const [mood, setMood] = useState(3);
  const [stress, setStress] = useState(3);
  const [sleep, setSleep] = useState(7);
  const [journal, setJournal] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [checkinOpen, setCheckinOpen] = useState(false);

  const [chatOpen, setChatOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const chatBottom = useRef<HTMLDivElement>(null);

  const [newTodoTitle, setNewTodoTitle] = useState("");
  const [addingTodo, setAddingTodo] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const fetchDashboard = useCallback(async () => {
    const d = await api<Dashboard>(`/api/sessions/${id}/dashboard`);
    setDash(d);
    setLoading(false);
  }, [id]);

  useEffect(() => { fetchDashboard(); }, [fetchDashboard]);
  useEffect(() => { chatBottom.current?.scrollIntoView({ behavior: "smooth" }); }, [messages]);
  useEffect(() => {
    if (!toast) return;
    const t = setTimeout(() => setToast(null), 3500);
    return () => clearTimeout(t);
  }, [toast]);

  async function handleCheckin(e: FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    try {
      await api(`/api/sessions/${id}/checkin`, {
        method: "POST",
        body: JSON.stringify({ mood_score: mood, stress_level: stress, sleep_hours: sleep, journal_text: journal }),
      });
      await fetchDashboard();
      setJournal("");
      setCheckinOpen(false);
      setToast("Check-in submitted!");
    } finally { setSubmitting(false); }
  }

  async function sendChat(e: FormEvent) {
    e.preventDefault();
    const text = chatInput.trim();
    if (!text) return;
    setChatInput("");
    setMessages((m) => [...m, { role: "user", content: text }]);
    setChatLoading(true);
    try {
      const res = await api<{ reply: string; schedule_updated?: boolean }>(`/api/sessions/${id}/chat`, {
        method: "POST",
        body: JSON.stringify({ message: text }),
      });
      setMessages((m) => [...m, { role: "assistant", content: res.reply }]);
      if (res.schedule_updated) {
        setToast("Schedule updated!");
        await fetchDashboard();
      }
    } catch {
      setMessages((m) => [...m, { role: "assistant", content: "Sorry, something went wrong." }]);
    } finally { setChatLoading(false); }
  }

  async function toggleTodo(todoId: string, completed: boolean) {
    setDash((prev) => prev ? {
      ...prev,
      todos: prev.todos.map((t) => t.id === todoId ? { ...t, completed: !completed } : t),
    } : prev);
    try {
      await api(`/api/sessions/${id}/todos/${todoId}`, {
        method: "PATCH",
        body: JSON.stringify({ completed: !completed }),
      });
    } catch {
      setDash((prev) => prev ? {
        ...prev,
        todos: prev.todos.map((t) => t.id === todoId ? { ...t, completed } : t),
      } : prev);
    }
  }

  async function deleteTodo(todoId: string) {
    const prev = dash?.todos ?? [];
    setDash((p) => p ? { ...p, todos: p.todos.filter((t) => t.id !== todoId) } : p);
    try {
      await api(`/api/sessions/${id}/todos/${todoId}`, { method: "DELETE" });
    } catch {
      setDash((p) => p ? { ...p, todos: prev } : p);
    }
  }

  async function addTodo(e: FormEvent) {
    e.preventDefault();
    if (!newTodoTitle.trim()) return;
    setAddingTodo(true);
    try {
      const created = await api<TodoItem>(`/api/sessions/${id}/todos`, {
        method: "POST",
        body: JSON.stringify({ title: newTodoTitle.trim(), category: "other" }),
      });
      setDash((prev) => prev ? { ...prev, todos: [...prev.todos, created] } : prev);
      setNewTodoTitle("");
    } finally { setAddingTodo(false); }
  }

  if (loading) {
    return (
      <div className="dash-loading">
        <motion.div className="dash-loading-spinner"
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: "linear" }} />
        <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
          Loading your dashboard…
        </motion.p>
      </div>
    );
  }

  const moodScore = dash?.mood_score ?? 3;
  const mi = getMoodIdx(moodScore);
  const subjects = dash?.subjects ?? [];
  const todos = dash?.todos ?? [];
  const completedTodos = todos.filter(t => t.completed).length;
  const totalTodos = todos.length;

  return (
    <div className="dash" role="main" aria-label="Dashboard">
      {/* TOAST */}
      <AnimatePresence>
        {toast && (
          <motion.div className="toast"
            initial={{ opacity: 0, y: -40 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -40 }}>
            <span className="toast-icon">✨</span> {toast}
          </motion.div>
        )}
      </AnimatePresence>

      {/* HEADER */}
      <motion.header className="dash-header" role="banner"
        initial={{ opacity: 0, y: -12 }} animate={{ opacity: 1, y: 0 }}>
        <div className="dash-header-brand">
          <div className="dash-logo">MA</div>
          <h1>MindAnchor</h1>
        </div>
        <div className="dash-header-actions">
          <Link to="/sessions" className="btn btn-ghost btn-sm">My journeys</Link>
          <button className="btn btn-ghost btn-sm" onClick={() => setCheckinOpen(!checkinOpen)}>
            {checkinOpen ? "Close" : "Check-in"}
          </button>
          <button className="btn btn-ghost btn-sm" onClick={logout}>Log out</button>
        </div>
      </motion.header>

      {/* RISK */}
      {dash?.risk_flag && (
        <motion.div className="dash-risk" initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }}>
          ⚠️ {dash.risk_message || "Please reach out to someone if you need support."}
        </motion.div>
      )}

      {/* MAIN GRID */}
      <div className="dash-grid">
        {/* LEFT COLUMN */}
        <div className="dash-col-left">
          {/* MOOD CARD */}
          <motion.div className="dash-card dash-mood-card"
            initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}>
            <div className="dash-mood-top">
              <motion.div className="dash-mood-ring"
                style={{
                  borderColor: moodColors[mi],
                  boxShadow: `0 0 32px ${moodColors[mi]}40`,
                  background: `radial-gradient(circle, ${moodColors[mi]}10 0%, transparent 70%)`,
                }}
                initial={{ scale: 0.7, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                transition={{ type: "spring", stiffness: 120, damping: 10 }}>
                <span className="dash-mood-emoji">{moodEmojis[mi]}</span>
                <span className="dash-mood-pct">{((moodScore / 5) * 100).toFixed(0)}%</span>
              </motion.div>
              <div className="dash-mood-info">
                <div className="dash-mood-label">{moodLabels[mi]}</div>
                <div className="dash-mood-sub">
                  Stress: <strong style={{ color: "var(--warning)" }}>{dash?.stress_level ?? "–"}/5</strong>
                </div>
                <p className="dash-mood-msg">
                  {moodScore >= 4 ? "You're doing great! Keep it up." :
                    moodScore >= 3 ? "You're doing okay. Small steps matter." :
                      "Hang in there. It's okay to not be okay."}
                </p>
              </div>
            </div>

            {/* TREND */}
            <div className="dash-trend">
              <div className="dash-card-label">7-day trend</div>
              {(dash?.mood_trend?.length ?? 0) > 0 ? (
                <div className="dash-trend-chart">
                  {dash!.mood_trend.map((v, i) => {
                    const idx = getMoodIdx(v);
                    return (
                      <div key={i} className="dash-trend-col">
                        <motion.div className="dash-trend-bar"
                          style={{ background: moodColors[idx] }}
                          initial={{ height: 0 }}
                          animate={{ height: `${Math.max((v / 5) * 100, 8)}%` }}
                          transition={{ delay: 0.4 + i * 0.06, duration: 0.4 }} />
                        <span className="dash-trend-dot">{moodEmojis[idx]}</span>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p className="dash-empty-hint">Trend appears after a few check-ins</p>
              )}
            </div>
          </motion.div>

          {/* PATTERNS + ACTIVITIES */}
          <motion.div className="dash-card"
            initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}>
            <div className="dash-card-label">Patterns & Insights</div>
            {(dash?.patterns?.length ?? 0) > 0 ? (
              <div className="dash-tags">
                {dash!.patterns.map((p, i) => <span key={i} className="tag">{p}</span>)}
              </div>
            ) : (
              <p className="dash-empty-hint">Patterns appear after a few entries</p>
            )}
          </motion.div>

          <motion.div className="dash-card"
            initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.25 }}>
            <div className="dash-card-label">Suggested Activities</div>
            {(dash?.activities?.length ?? 0) > 0 ? (
              <div className="dash-activities">
                {dash!.activities.map((a, i) => (
                  <div className="dash-activity" key={i}>
                    <span className="dash-activity-dot" />
                    <div>
                      <strong>{a.name}</strong>
                      {a.description && <p>{a.description}</p>}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="dash-empty-hint">Activities will be suggested after onboarding</p>
            )}
          </motion.div>
        </div>

        {/* RIGHT COLUMN */}
        <div className="dash-col-right">
          {/* SCHEDULE / TODOS */}
          <motion.div className="dash-card dash-schedule-card"
            initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.15 }}>
            <div className="dash-schedule-header">
              <div className="dash-card-label">Today's Schedule</div>
              {totalTodos > 0 && (
                <span className="dash-progress-badge">
                  {completedTodos}/{totalTodos} done
                </span>
              )}
            </div>

            {todos.length > 0 ? (
              <div className="dash-todos">
                {todos.map((todo) => (
                  <motion.div key={todo.id}
                    className={`dash-todo${todo.completed ? " dash-todo-done" : ""}`}
                    layout
                    initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }}>
                    <button className="dash-todo-check" onClick={() => toggleTodo(todo.id, todo.completed)}>
                      {todo.completed && <span>✓</span>}
                    </button>
                    <div className="dash-todo-body">
                      <span className="dash-todo-time">{todo.time_slot || ""}</span>
                      <span className="dash-todo-title">{todo.title}</span>
                    </div>
                    <span className="dash-todo-cat">{CATEGORY_EMOJI[todo.category] || "📌"}</span>
                    <button className="dash-todo-del" onClick={() => deleteTodo(todo.id)}>×</button>
                  </motion.div>
                ))}
              </div>
            ) : (
              <div className="dash-empty-state">
                <span>📋</span>
                <p>No schedule yet.<br />Chat with the AI counselor to generate one!</p>
              </div>
            )}

            <form className="dash-todo-add" onSubmit={addTodo}>
              <input value={newTodoTitle} onChange={(e) => setNewTodoTitle(e.target.value)}
                placeholder="Add a task…" disabled={addingTodo} />
              <button className="btn btn-primary btn-sm" type="submit"
                disabled={addingTodo || !newTodoTitle.trim()}>+</button>
            </form>
          </motion.div>

          {/* SUBJECTS */}
          {subjects.length > 0 && (
            <motion.div className="dash-card"
              initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.25 }}>
              <div className="dash-card-label">Your Subjects</div>
              <div className="dash-subjects">
                {subjects.map((subj, i) => (
                  <motion.div key={i} className="dash-subject"
                    initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 + i * 0.06 }}>
                    <div className="dash-subject-top">
                      <span className="dash-subject-icon">{SUBJECT_ICONS[subj.icon] || "📖"}</span>
                      <h4>{subj.name}</h4>
                    </div>
                    <p className="dash-subject-desc">{subj.description}</p>
                    {subj.resources?.length > 0 && (
                      <div className="dash-subject-links">
                        {subj.resources.map((r, j) => (
                          <a key={j} href={r.url || "#"} target="_blank" rel="noopener noreferrer">
                            {r.title}
                          </a>
                        ))}
                      </div>
                    )}
                  </motion.div>
                ))}
              </div>
            </motion.div>
          )}
        </div>
      </div>

      {/* CHECK-IN DRAWER */}
      <AnimatePresence>
        {checkinOpen && (
          <motion.div className="dash-checkin-overlay"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={() => setCheckinOpen(false)}>
            <motion.div className="dash-checkin"
              initial={{ opacity: 0, y: 40 }} animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 40 }}
              onClick={(e) => e.stopPropagation()}>
              <div className="dash-card-label">Daily Check-in</div>
              <form onSubmit={handleCheckin}>
                <div className="slider-row">
                  <label>Mood</label>
                  <input type="range" min={1} max={5} value={mood} onChange={(e) => setMood(+e.target.value)} />
                  <span>{moodEmojis[mood - 1]}</span>
                </div>
                <div className="slider-row">
                  <label>Stress</label>
                  <input type="range" min={1} max={5} value={stress} onChange={(e) => setStress(+e.target.value)} />
                  <span>{stress}</span>
                </div>
                <div className="slider-row">
                  <label>Sleep</label>
                  <input type="range" min={0} max={12} step={0.5} value={sleep} onChange={(e) => setSleep(+e.target.value)} />
                  <span>{sleep}h</span>
                </div>
                <textarea rows={2} placeholder="How was your day? (optional)" value={journal}
                  onChange={(e) => setJournal(e.target.value)} style={{ marginTop: "0.5rem" }} />
                <motion.button className="btn btn-primary" type="submit" disabled={submitting}
                  style={{ marginTop: "0.75rem", width: "100%" }}
                  whileTap={{ scale: 0.98 }}>
                  {submitting ? "Submitting…" : "Submit check-in"}
                </motion.button>
              </form>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <Disclaimer />

      {/* CHAT FAB */}
      <motion.button className="chat-fab" onClick={() => setChatOpen(!chatOpen)}
        whileHover={{ scale: 1.08 }} whileTap={{ scale: 0.92 }}
        initial={{ scale: 0 }} animate={{ scale: 1 }}
        transition={{ type: "spring", stiffness: 260, damping: 20, delay: 0.5 }}>
        {chatOpen ? "✕" : "💬"}
      </motion.button>

      {/* CHAT PANEL */}
      <AnimatePresence>
        {chatOpen && (
          <motion.div className="chat-panel"
            initial={{ opacity: 0, y: 24, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.95 }}
            transition={{ duration: 0.2 }}>
            <div className="chat-header">
              <div className="chat-header-dot" />
              <span>AI Counselor</span>
              <small>Ask me anything or update your schedule</small>
            </div>
            <div className="chat-messages" role="log" aria-label="Chat messages" aria-live="polite">
              {messages.length === 0 && (
                <div className="chat-welcome">
                  <span className="chat-welcome-icon">🧠</span>
                  <p>Hey! I'm here to help.</p>
                  <small>Talk about how you're feeling, or ask me to adjust your study schedule.</small>
                </div>
              )}
              {messages.map((m, i) => (
                <motion.div key={i}
                  className={`chat-msg chat-msg-${m.role}`}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.15 }}>
                  {m.content}
                </motion.div>
              ))}
              {chatLoading && (
                <div className="chat-msg chat-msg-assistant chat-typing">
                  <span /><span /><span />
                </div>
              )}
              <div ref={chatBottom} />
            </div>
            <form className="chat-input" onSubmit={sendChat} aria-label="Send message">
              <input value={chatInput} onChange={(e) => setChatInput(e.target.value)}
                placeholder="Type a message…" disabled={chatLoading} />
              <button type="submit" disabled={chatLoading || !chatInput.trim()}>
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
              </button>
            </form>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
