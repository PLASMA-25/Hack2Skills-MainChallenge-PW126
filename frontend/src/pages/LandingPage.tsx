import { Link, useLocation } from "react-router-dom";
import { motion } from "framer-motion";
import AuthPage from "./AuthPage";

const features = [
  { icon: "🧠", title: "AI Counselor", desc: "Talk to an empathetic AI that understands exam stress and Indian student culture" },
  { icon: "📊", title: "Smart Dashboard", desc: "Track mood, stress, sleep patterns with dynamic charts and insights" },
  { icon: "📅", title: "AI Study Schedule", desc: "Get a personalized daily schedule that adapts to your mood and goals" },
  { icon: "📚", title: "Subject Resources", desc: "Curated study materials and references for your specific exam" },
  { icon: "💬", title: "Chat-Driven Updates", desc: "Just tell the AI to change your schedule — it updates in real-time" },
  { icon: "🛡️", title: "Crisis Support", desc: "Automatic distress detection with Indian helpline numbers" },
];

const fadeUp = (delay: number) => ({
  initial: { opacity: 0, y: 24 },
  animate: { opacity: 1, y: 0 },
  transition: { delay, duration: 0.5, ease: [0.25, 0.46, 0.45, 0.94] as [number, number, number, number] },
});

export default function LandingPage() {
  const location = useLocation();
  const showAuth = location.pathname === "/login" || location.pathname === "/signup";

  if (showAuth) return <AuthPage />;

  return (
    <div className="landing" role="main" aria-label="MindAnchor landing page">
      <div className="landing-bg-orb landing-bg-orb-1" />
      <div className="landing-bg-orb landing-bg-orb-2" />
      <div className="landing-bg-orb landing-bg-orb-3" />

      {/* NAV */}
      <motion.nav className="landing-nav" {...fadeUp(0)}>
        <div className="landing-nav-brand">
          <div className="header-brand-icon">MA</div>
          <span className="landing-nav-name">MindAnchor</span>
        </div>
        <div className="landing-nav-links">
          <Link to="/login" className="btn btn-outline btn-sm">Sign in</Link>
          <Link to="/signup" className="btn btn-primary btn-sm">Get started</Link>
        </div>
      </motion.nav>

      {/* HERO */}
      <section className="landing-hero" aria-label="Hero">
        <motion.div className="landing-hero-badge" {...fadeUp(0.15)}>
          For JEE, NEET, UPSC, GATE & Board Exam students
        </motion.div>
        <motion.h1 className="landing-hero-title" {...fadeUp(0.25)}>
          Your mental wellness <br />
          <span className="gradient-text">companion for exam prep</span>
        </motion.h1>
        <motion.p className="landing-hero-desc" {...fadeUp(0.35)}>
          MindAnchor helps you manage stress, track your mood, and stay balanced
          during the most intense phase of your academic journey. AI-powered,
          culturally aware, and built for Indian students.
        </motion.p>
        <motion.div className="landing-hero-actions" {...fadeUp(0.45)}>
          <Link to="/signup" className="btn btn-primary btn-lg">
            Start your journey
            <span style={{ marginLeft: "0.4rem" }}>→</span>
          </Link>
          <Link to="/login" className="btn btn-ghost btn-lg">
            I have an account
          </Link>
        </motion.div>
      </section>

      {/* FEATURES */}
      <section className="landing-features" aria-label="Features">
        <motion.h2 className="landing-section-title" {...fadeUp(0.2)}>
          Everything you need to <span className="gradient-text">stay on track</span>
        </motion.h2>
        <div className="features-grid">
          {features.map((f, i) => (
            <motion.div key={i} className="feature-card" {...fadeUp(0.3 + i * 0.08)}>
              <div className="feature-icon">{f.icon}</div>
              <h3>{f.title}</h3>
              <p>{f.desc}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* CTA */}
      <motion.section className="landing-cta" {...fadeUp(0.3)}>
        <h2>Ready to take care of <span className="gradient-text">your mind</span>?</h2>
        <p>Free to use. No credit card required. Built with care for students like you.</p>
        <Link to="/signup" className="btn btn-primary btn-lg">
          Create free account →
        </Link>
      </motion.section>

      {/* FOOTER */}
      <footer className="landing-footer">
        <p>MindAnchor — Built with care for Indian exam-prep students</p>
        <p className="landing-footer-disclaimer">
          This is not a substitute for professional mental health care.
          If you're in crisis, please call iCall (9152987821) or Kiran (1800-599-0019).
        </p>
      </footer>
    </div>
  );
}
