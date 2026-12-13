import { useState } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import {
  ArrowRight,
  Network,
  ScanSearch,
  Code2,
  GitBranch,
  Eye,
  EyeOff,
} from "lucide-react";
import { useAuth } from "../context/contexts";
import { ThemeToggle, ErrorNotice } from "../components/ui";

export function PublicNav() {
  return (
    <nav className="public-nav">
      <Link className="wordmark" to="/">
        <span className="brand-symbol">a.</span>AlgoAdapt <sup>DSA</sup>
      </Link>
      <div className="actions">
        <ThemeToggle />
        <Link to="/login">Sign in</Link>
        <Link className="button primary" to="/register">
          Get started <ArrowRight size={16} />
        </Link>
      </div>
    </nav>
  );
}
function DemoButton() {
  const { loginDemo } = useAuth();
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(null);
  return (
    <div>
      <button
        className="secondary"
        disabled={busy}
        onClick={async () => {
          setBusy(true);
          setError(null);
          try {
            await loginDemo();
            navigate("/dashboard");
          } catch (e) {
            setError(e);
          } finally {
            setBusy(false);
          }
        }}
      >
        {busy ? "Opening your workspace…" : "Try Demo Learner"}
        <ArrowRight size={16} />
      </button>
      <ErrorNotice error={error} />
    </div>
  );
}
export function LandingPage() {
  return (
    <div className="public">
      <PublicNav />
      <main>
        <section className="landing-hero">
          <div>
            <p className="eyebrow">
              <span className="small-line" /> A MORE THOUGHTFUL WAY TO LEARN DSA
            </p>
            <h1>
              Diagnose how you <em>think</em> about DSA,
              <br />
              not just whether you passed.
            </h1>
            <p className="lead">
              Move beyond the verdict. Turn your reasoning into clear evidence,
              meaningful practice, and understanding that stays with you.
            </p>
            <div className="actions">
              <Link className="button primary" to="/register">
                Get Started <ArrowRight size={17} />
              </Link>
              <DemoButton />
            </div>
            <p className="tiny">
              16 topics · 163 concepts · Python, Java & C++
            </p>
          </div>
          <div className="hero-diagram">
            <div className="diagram-heading">
              <span className="eyebrow">How AlgoAdapt Works</span>
              <span className="badge">01 — 04</span>
            </div>
            {[
              ["01", "Solve & Explain", "Write your code or answer and share your thinking."],
              [
                "02",
                "Spot Logic Gaps",
                "Get clear feedback on where your approach breaks down.",
              ],
              [
                "03",
                "Track True Mastery",
                "See which DSA patterns are solid and where to improve.",
              ],
              [
                "04",
                "Practice What Matters Next",
                "Move smoothly to the right follow-up problem for your level.",
              ],
            ].map(([n, title, body]) => (
              <div className="loop-step" key={n}>
                <span className="step-number">{n}</span>
                <div>
                  <h3>{title}</h3>
                  <p>{body}</p>
                </div>
                {n !== "04" && <span className="loop-arrow">↓</span>}
              </div>
            ))}
            <div className="loop-caption">
              Built for deep algorithmic understanding
            </div>
          </div>
        </section>
        <section className="showcase">
          <div className="section-heading">
            <div>
              <p className="eyebrow">BUILT AROUND YOUR THINKING</p>
              <h2>Every attempt tells a story.</h2>
            </div>
            <p>Make the next one count.</p>
          </div>
          <div className="grid four">
            {[
              [
                Network,
                "The bigger picture",
                "Explore a 16-topic mind map and see how concepts connect.",
              ],
              [
                ScanSearch,
                "Evidence before labels",
                "Misconception candidates require evidence. Uncertainty leads to abstention.",
              ],
              [
                Code2,
                "More than one approach",
                "Discover multiple approaches in Python, Java, and C++.",
              ],
              [
                GitBranch,
                "A measurable difference",
                "Compare adaptive practice with a fixed-order control baseline.",
              ],
            ].map(([Icon, title, body]) => (
              <article className="card feature" key={title}>
                <Icon size={25} />
                <h3>{title}</h3>
                <p>{body}</p>
              </article>
            ))}
          </div>
        </section>
      </main>
      <footer className="public-footer">
        AlgoAdapt <span>Practice deliberately. Understand deeply.</span>
        <Link to="/login">Open your workspace ↗</Link>
      </footer>
    </div>
  );
}
export function AuthPage({ register = false }) {
  const auth = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [visible, setVisible] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(null);
  async function submit(e) {
    e.preventDefault();
    const fields = Object.fromEntries(new FormData(e.currentTarget));
    if (new TextEncoder().encode(fields.password).length > 72) {
      setError("Password must be at most 72 UTF-8 bytes.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await (register ? auth.register : auth.login)(fields);
      navigate(location.state?.from || "/dashboard", { replace: true });
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="public">
      <PublicNav />
      <main className="auth-layout">
        <section className="auth-showcase">
          <p className="eyebrow">A SPACE FOR BETTER REASONING</p>
          <h1>
            Build understanding.
            <br />
            <em>One insight at a time.</em>
          </h1>
          <p className="lead">
            Your mistakes are useful evidence. Your next question is a
            deliberate step forward.
          </p>
          <div className="auth-stat-grid">
            {[
              "16 Topics",
              "163 Concepts",
              "3 Languages",
              "Beta-Bernoulli Mastery",
            ].map((x) => (
              <div key={x}>{x}</div>
            ))}
          </div>
          <blockquote>
            “The goal isn’t another accepted answer. It’s knowing why it works.”
          </blockquote>
        </section>
        <section className="auth-card card">
          <p className="eyebrow">
            {register ? "YOUR NEXT CHAPTER" : "WELCOME BACK"}
          </p>
          <h2>{register ? "Create your workspace" : "Sign in to AlgoAdapt"}</h2>
          <p>
            {register
              ? "Start with curiosity. Build with evidence."
              : "Pick up where your thinking left off."}
          </p>
          <form onSubmit={submit}>
            {register && (
              <label>
                Full name
                <input
                  name="full_name"
                  required
                  maxLength={200}
                  autoComplete="name"
                  placeholder="Your name"
                />
              </label>
            )}
            <label>
              Email address
              <input
                name="email"
                type="email"
                required
                maxLength={320}
                autoComplete="email"
                placeholder="you@example.com"
              />
            </label>
            <label>
              Password
              <div className="password-field">
                <input
                  name="password"
                  type={visible ? "text" : "password"}
                  required
                  minLength={register ? 8 : 1}
                  maxLength={72}
                  autoComplete={register ? "new-password" : "current-password"}
                  placeholder={
                    register ? "At least 8 characters" : "Your password"
                  }
                />
                <button
                  type="button"
                  onClick={() => setVisible(!visible)}
                  aria-label={visible ? "Hide password" : "Show password"}
                >
                  {visible ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>
            <ErrorNotice error={error} />
            <button className="primary full-width" disabled={busy}>
              {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
              <ArrowRight size={16} />
            </button>
          </form>
          {!register && (
            <>
              <div className="divider">OR EXPLORE FIRST</div>
              <DemoButton />
            </>
          )}
          <p className="auth-switch">
            {register ? "Already have an account?" : "New to AlgoAdapt?"}{" "}
            <Link to={register ? "/login" : "/register"}>
              {register ? "Sign in" : "Create an account"}
            </Link>
          </p>
        </section>
      </main>
    </div>
  );
}
