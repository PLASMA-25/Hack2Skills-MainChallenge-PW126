import { FormEvent, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../api/client";
import { useAuth } from "../stores/authStore";

type Mode = "login" | "signup" | "verify_otp";

const DEMO_EMAIL = "demo_user@demo.com";
const DEMO_PASS = "demo1234";

function GoogleIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24">
      <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4" />
      <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853" />
      <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05" />
      <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335" />
    </svg>
  );
}

const pageVariants = {
  initial: { opacity: 0, x: 30 },
  animate: { opacity: 1, x: 0 },
  exit: { opacity: 0, x: -30 },
};

export default function AuthPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setToken } = useAuth();

  const initialMode: Mode = location.pathname === "/signup" ? "signup" : "login";
  const [mode, setMode] = useState<Mode>(initialMode);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otp, setOtp] = useState("");
  const [otpPurpose, setOtpPurpose] = useState<"signup" | "login">("signup");
  const [error, setError] = useState("");
  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [loading, setLoading] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(0);

  const passwordHint =
    mode === "login" && password.length > 0 && password.length < 8
      ? "Password must be at least 8 characters."
      : "";

  useEffect(() => {
    if (resendCooldown <= 0) return;
    const t = setTimeout(() => setResendCooldown((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [resendCooldown]);

  function switchMode(next: Mode) {
    setMode(next);
    setError("");
    setEmailError("");
    setPasswordError("");
    setOtp("");
  }

  function applyLoginError(msg: string) {
    if (msg.includes("No account exists")) {
      setEmailError(msg);
      setPasswordError("");
      setError("");
    } else if (msg.includes("Incorrect password")) {
      setPasswordError(msg);
      setEmailError("");
      setError("");
    } else {
      setError(msg);
      setEmailError("");
      setPasswordError("");
    }
  }

  async function handleLogin(e: FormEvent) {
    e.preventDefault();
    setError(""); setEmailError(""); setPasswordError("");
    if (password.length < 8) { setPasswordError("Password must be at least 8 characters."); return; }
    setLoading(true);
    try {
      const res = await api<{ demo?: boolean; access_token?: string; otp_purpose?: string }>("/api/auth/login", {
        method: "POST", body: JSON.stringify({ email: email.trim(), password }),
      });
      if (res.demo && res.access_token) {
        setToken(res.access_token);
        navigate("/sessions", { replace: true });
        return;
      }
      setOtpPurpose((res.otp_purpose as "login") || "login");
      setOtp("");
      switchMode("verify_otp");
    } catch (err) {
      applyLoginError(err instanceof Error ? err.message : "Sign in failed.");
    } finally { setLoading(false); }
  }

  async function handleSignup(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (password.length < 8) { setError("Password must be at least 8 characters."); return; }
    setLoading(true);
    try {
      const res = await api<{ otp_purpose: string }>("/api/auth/signup", {
        method: "POST", body: JSON.stringify({ email: email.trim(), password }),
      });
      setOtpPurpose((res.otp_purpose as "signup") || "signup");
      setOtp("");
      switchMode("verify_otp");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign up failed.");
    } finally { setLoading(false); }
  }

  async function handleVerifyOtp(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api<{ access_token: string }>("/api/auth/verify-otp", {
        method: "POST", body: JSON.stringify({ email: email.trim(), token: otp.trim(), purpose: otpPurpose }),
      });
      setToken(res.access_token);
      navigate("/sessions", { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    } finally { setLoading(false); }
  }

  async function handleResend() {
    if (resendCooldown > 0) return;
    setLoading(true);
    try {
      await api("/api/auth/resend-otp", {
        method: "POST", body: JSON.stringify({ email: email.trim(), purpose: otpPurpose }),
      });
      setResendCooldown(60);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not resend code.");
    } finally { setLoading(false); }
  }

  async function startGoogle() {
    try {
      const { url } = await api<{ url: string }>("/api/auth/oauth/google");
      window.location.href = url;
    } catch { setError("Google sign in not available."); }
  }

  const titles: Record<Mode, string> = {
    login: "Welcome back",
    signup: "Create your account",
    verify_otp: otpPurpose === "login" ? "Confirm sign in" : "Verify your email",
  };
  const subtitles: Record<Mode, string> = {
    login: "Sign in to continue your wellness journey.",
    signup: "Start your mental wellness journey with MindAnchor.",
    verify_otp: `Enter the 6-digit code we sent to ${email || "your email"}.`,
  };

  function fillDemo() {
    setEmail(DEMO_EMAIL);
    setPassword(DEMO_PASS);
    if (mode !== "login") switchMode("login");
  }

  return (
    <div className="auth-wrapper">
      <div className="auth-bg-orb auth-bg-orb-1" />
      <div className="auth-bg-orb auth-bg-orb-2" />

      {/* Demo credentials banner for reviewers */}
      <motion.div className="demo-banner"
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.6, duration: 0.4 }}>
        <span className="demo-banner-icon">&#9432;</span>
        <span>
          <strong>Demo account</strong> &mdash;{" "}
          <code>{DEMO_EMAIL}</code> / <code>{DEMO_PASS}</code>
        </span>
        <button className="demo-banner-btn" type="button" onClick={fillDemo}>
          Use demo
        </button>
      </motion.div>

      <motion.div
        className="auth-card"
        initial={{ opacity: 0, y: 20, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: "easeOut" }}
      >
        <motion.div
          className="auth-logo"
          initial={{ rotate: -10 }}
          animate={{ rotate: 0 }}
          transition={{ type: "spring", stiffness: 200 }}
        >
          MA
        </motion.div>

        <AnimatePresence mode="wait">
          <motion.div
            key={mode}
            variants={pageVariants}
            initial="initial"
            animate="animate"
            exit="exit"
            transition={{ duration: 0.25 }}
          >
            <h2 className="auth-title">{titles[mode]}</h2>
            <p className="auth-subtitle">{subtitles[mode]}</p>

            {(mode === "login" || mode === "signup") && (
              <>
                <motion.button
                  className="btn-google"
                  type="button"
                  onClick={startGoogle}
                  whileHover={{ scale: 1.02 }}
                  whileTap={{ scale: 0.98 }}
                >
                  <GoogleIcon />
                  {mode === "login" ? "Sign in" : "Sign up"} with Google
                </motion.button>
                <div className="auth-divider">
                  {mode === "login" ? "or continue with email" : "or sign up with email"}
                </div>
              </>
            )}

            {mode === "login" && (
              <form onSubmit={handleLogin}>
                <div className="form-group">
                  <label className="form-label">Email</label>
                  <input type="email" required autoComplete="email" value={email}
                    onChange={(e) => { setEmail(e.target.value); setEmailError(""); setError(""); }}
                    className={`form-input${emailError ? " error" : ""}`} />
                  {emailError && <p className="field-error">{emailError}</p>}
                </div>
                <div className="form-group">
                  <label className="form-label">Password</label>
                  <input type="password" required minLength={8} autoComplete="current-password" value={password}
                    onChange={(e) => { setPassword(e.target.value); setPasswordError(""); setError(""); }}
                    className={`form-input${passwordError || passwordHint ? " error" : ""}`} />
                  {(passwordError || passwordHint) && <p className="field-error">{passwordError || passwordHint}</p>}
                </div>
                {error && <p className="form-error">{error}</p>}
                <motion.button className="btn btn-primary" type="submit"
                  disabled={loading || password.length < 8 || !email.trim()}
                  whileHover={{ scale: 1.01 }} whileTap={{ scale: 0.99 }}>
                  {loading ? "Signing in\u2026" : "Sign in"}
                </motion.button>
              </form>
            )}

            {mode === "signup" && (
              <form onSubmit={handleSignup}>
                <div className="form-group">
                  <label className="form-label">Email</label>
                  <input type="email" required autoComplete="email" value={email}
                    onChange={(e) => setEmail(e.target.value)} className="form-input" />
                </div>
                <div className="form-group">
                  <label className="form-label">Password</label>
                  <input type="password" required minLength={8} autoComplete="new-password" value={password}
                    onChange={(e) => setPassword(e.target.value)} className="form-input" />
                </div>
                {error && <p className="form-error">{error}</p>}
                <motion.button className="btn btn-primary" type="submit" disabled={loading}
                  whileHover={{ scale: 1.01 }} whileTap={{ scale: 0.99 }}>
                  {loading ? "Creating account\u2026" : "Create account"}
                </motion.button>
              </form>
            )}

            {mode === "verify_otp" && (
              <form onSubmit={handleVerifyOtp}>
                <div className="form-group">
                  <label className="form-label">Verification code</label>
                  <input type="text" required inputMode="numeric" autoComplete="one-time-code"
                    pattern="\d{6}" maxLength={6} placeholder="000000" value={otp}
                    onChange={(e) => setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))}
                    className="form-input form-input-otp" />
                </div>
                {error && <p className="form-error">{error}</p>}
                <motion.button className="btn btn-primary" type="submit"
                  disabled={loading || otp.length !== 6}
                  whileHover={{ scale: 1.01 }} whileTap={{ scale: 0.99 }}>
                  {loading ? "Verifying\u2026" : "Verify and continue"}
                </motion.button>
                <div className="resend-row">
                  <button className="text-link" type="button"
                    disabled={loading || resendCooldown > 0} onClick={handleResend}>
                    {resendCooldown > 0 ? `Resend code in ${resendCooldown}s` : "Resend verification code"}
                  </button>
                </div>
              </form>
            )}

            {mode === "login" && (
              <p className="auth-switch">No account?{" "}
                <button type="button" onClick={() => switchMode("signup")}>Sign up</button>
              </p>
            )}
            {mode === "signup" && (
              <p className="auth-switch">Already have an account?{" "}
                <button type="button" onClick={() => switchMode("login")}>Sign in</button>
              </p>
            )}
            {mode === "verify_otp" && (
              <p className="auth-switch">Wrong email?{" "}
                <button type="button" onClick={() => switchMode(otpPurpose === "login" ? "login" : "signup")}>Start over</button>
              </p>
            )}
          </motion.div>
        </AnimatePresence>
      </motion.div>
    </div>
  );
}
