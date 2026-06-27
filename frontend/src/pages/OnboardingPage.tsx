import { FormEvent, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { api } from "../api/client";

export default function OnboardingPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [age, setAge] = useState<number | "">("");
  const [gender, setGender] = useState("");
  const [examType, setExamType] = useState("NEET");
  const [daysToExam, setDaysToExam] = useState<number | "">("");
  const [studyHours, setStudyHours] = useState<number | "">("");
  const [mood, setMood] = useState(3);
  const [journal, setJournal] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const moodEmojis = ["😞", "😟", "😐", "🙂", "😊"];

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api(`/api/sessions/${id}/onboarding`, {
        method: "POST",
        body: JSON.stringify({
          display_name: name || undefined,
          age: age || undefined,
          gender: gender || undefined,
          exam_type: examType,
          days_to_exam: daysToExam || undefined,
          study_hours_per_day: studyHours || undefined,
          mood_score: mood,
          journal_text: journal,
        }),
      });
      navigate(`/sessions/${id}`, { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="container">
      <motion.div
        className="header"
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
      >
        <div className="header-brand">
          <div className="header-brand-icon">MA</div>
          <h1>MindAnchor</h1>
        </div>
        <Link
          to="/sessions"
          className="btn btn-outline"
          style={{ padding: "0.4rem 0.75rem", fontSize: "0.8rem" }}
        >
          &larr; Back
        </Link>
      </motion.div>

      <motion.div
        className="card onboarding-card"
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <h2 style={{ marginBottom: "0.3rem", fontSize: "1.3rem" }}>
          Setup your journey
        </h2>
        <p
          style={{
            color: "var(--text-muted)",
            fontSize: "0.88rem",
            marginBottom: "1.5rem",
          }}
        >
          Tell us about yourself so we can personalise your experience.
        </p>

        <form onSubmit={submit}>
          {/* --- Name --- */}
          <div className="form-group">
            <label className="form-label">Your name</label>
            <input
              className="form-input"
              type="text"
              placeholder="e.g. Arjun"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>

          {/* --- Age + Gender row --- */}
          <div className="grid-2">
            <div className="form-group">
              <label className="form-label">Age</label>
              <input
                className="form-input"
                type="number"
                min={13}
                max={40}
                placeholder="17"
                value={age}
                onChange={(e) =>
                  setAge(e.target.value ? parseInt(e.target.value) : "")
                }
              />
            </div>
            <div className="form-group">
              <label className="form-label">Gender</label>
              <select
                className="form-input"
                value={gender}
                onChange={(e) => setGender(e.target.value)}
              >
                <option value="">Select...</option>
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Non-binary">Non-binary</option>
                <option value="Prefer not to say">Prefer not to say</option>
              </select>
            </div>
          </div>

          {/* --- Exam type --- */}
          <div className="form-group">
            <label className="form-label">What are you preparing for?</label>
            <select
              className="form-input"
              value={examType}
              onChange={(e) => setExamType(e.target.value)}
            >
              <option>NEET</option>
              <option>JEE</option>
              <option>GATE</option>
              <option>UPSC</option>
              <option>Board Exams</option>
              <option>Other</option>
            </select>
          </div>

          {/* --- Days to exam + Study hours row --- */}
          <div className="grid-2">
            <div className="form-group">
              <label className="form-label">Days until exam (optional)</label>
              <input
                className="form-input"
                type="number"
                min={1}
                max={730}
                placeholder="90"
                value={daysToExam}
                onChange={(e) =>
                  setDaysToExam(e.target.value ? parseInt(e.target.value) : "")
                }
              />
            </div>
            <div className="form-group">
              <label className="form-label">Study hours/day (optional)</label>
              <input
                className="form-input"
                type="number"
                min={0}
                max={18}
                step={0.5}
                placeholder="8"
                value={studyHours}
                onChange={(e) =>
                  setStudyHours(
                    e.target.value ? parseFloat(e.target.value) : ""
                  )
                }
              />
            </div>
          </div>

          {/* --- Mood slider --- */}
          <div className="form-group">
            <label className="form-label">
              How are you feeling right now? {moodEmojis[mood - 1]}
            </label>
            <div className="slider-row">
              <label>Mood</label>
              <input
                type="range"
                min={1}
                max={5}
                value={mood}
                onChange={(e) => setMood(+e.target.value)}
              />
              <span>{mood}</span>
            </div>
          </div>

          {/* --- Journal --- */}
          <div className="form-group">
            <label className="form-label">Journal (optional)</label>
            <textarea
              rows={4}
              placeholder="Anything on your mind? This helps our AI understand you better…"
              value={journal}
              onChange={(e) => setJournal(e.target.value)}
            />
          </div>

          {error && <p className="form-error">{error}</p>}

          <motion.button
            className="btn btn-primary"
            type="submit"
            disabled={loading}
            whileHover={{ scale: 1.01 }}
            whileTap={{ scale: 0.99 }}
          >
            {loading ? "Setting up\u2026" : "Start my journey \u2192"}
          </motion.button>
        </form>
      </motion.div>
    </div>
  );
}
