import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../api/client";
import { useAuth } from "../stores/authStore";

type Session = {
  id: string;
  title: string;
  onboarding_complete: boolean;
  exam_type?: string;
  status?: string;
  created_at: string;
};

const cardVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: (i: number) => ({
    opacity: 1, y: 0,
    transition: { delay: i * 0.08, duration: 0.4, ease: "easeOut" as const },
  }),
};

export default function SessionsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sessions, setSessions] = useState<Session[]>([]);
  const [max, setMax] = useState(5);
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");
  const [creating, setCreating] = useState(false);

  useEffect(() => {
    api<{ sessions: Session[]; max: number }>("/api/sessions").then((r) => {
      setSessions(r.sessions);
      setMax(r.max);
    });
  }, []);

  async function createSession(e: FormEvent) {
    e.preventDefault();
    setError("");
    setCreating(true);
    try {
      const s = await api<Session>("/api/sessions", {
        method: "POST",
        body: JSON.stringify({ title: title || "My wellness journey" }),
      });
      navigate(`/sessions/${s.id}/onboarding`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create journey");
    } finally { setCreating(false); }
  }

  const activeSessions = sessions.filter((s) => s.status !== "archived");
  const atCap = activeSessions.length >= max;

  return (
    <div className="container">
      <motion.div className="header" initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}>
        <div className="header-brand">
          <div className="header-brand-icon">MA</div>
          <h1>MindAnchor</h1>
        </div>
        <div className="header-user">
          <span>{user?.email}</span>
          <button className="btn btn-outline" type="button" onClick={logout}
            style={{ padding: "0.4rem 0.75rem", fontSize: "0.8rem" }}>
            Log out
          </button>
        </div>
      </motion.div>

      <motion.h2 initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.2 }}
        style={{ fontSize: "1.2rem", marginBottom: "1.25rem", color: "var(--text-muted)" }}>
        Your wellness journeys
      </motion.h2>

      {sessions.length === 0 && (
        <motion.div className="empty-state" initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }}>
          <div className="empty-state-icon">🧘</div>
          <p>No journeys yet. Create one below to get started.</p>
        </motion.div>
      )}

      <div className="grid-2">
        <AnimatePresence>
          {sessions.map((s, i) => (
            <motion.div className="session-card" key={s.id} custom={i}
              variants={cardVariants} initial="hidden" animate="visible"
              whileHover={{ scale: 1.02 }} transition={{ type: "spring", stiffness: 300 }}>
              <h3>{s.title}</h3>
              <p className="meta">{s.exam_type || "General"} &middot; {new Date(s.created_at).toLocaleDateString()}</p>
              <Link className="btn btn-primary"
                to={s.onboarding_complete ? `/sessions/${s.id}` : `/sessions/${s.id}/onboarding`}
                style={{ width: "auto", padding: "0.45rem 1rem", fontSize: "0.82rem" }}>
                {s.onboarding_complete ? "Open dashboard" : "Continue setup"}
              </Link>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>

      {!atCap ? (
        <motion.div className="new-journey" initial={{ opacity: 0, y: 15 }}
          animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
          <h3>+ Start a new journey</h3>
          <form onSubmit={createSession} style={{ maxWidth: 320, margin: "0 auto" }}>
            <div className="form-group">
              <input className="form-input" value={title}
                onChange={(e) => setTitle(e.target.value)} placeholder="e.g. NEET March prep" />
            </div>
            {error && <p className="form-error">{error}</p>}
            <motion.button className="btn btn-primary" type="submit" disabled={creating}
              style={{ width: "auto" }} whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}>
              {creating ? "Creating\u2026" : "Create journey"}
            </motion.button>
          </form>
        </motion.div>
      ) : (
        <div className="card" style={{ textAlign: "center", color: "var(--text-muted)", marginTop: "1.25rem" }}>
          Archive or use an existing journey (max {max}).
        </div>
      )}
    </div>
  );
}
