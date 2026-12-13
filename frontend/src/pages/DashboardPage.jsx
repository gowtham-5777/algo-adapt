import { Link } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import { api } from "../services/api";
import { useAuth } from "../context/contexts";
import { Resource, StartButton, Meter, Verdict } from "../components/ui";
import { flattenTree, percent, statusLabel, reasonLabel } from "../lib/data";
import { useResource } from "../hooks/useResource";
export default function DashboardPage() {
  const { user } = useAuth();
  const state = useResource((signal) =>
    Promise.all([
      api("/learners/me/progress", { signal }),
      api("/learners/me/history?page=1&page_size=5", { signal }),
      api("/curriculum/tree", { signal }),
    ]),
  );
  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">YOUR LEARNING, IN FOCUS</p>
        <h1>Welcome back, {user.full_name?.split(" ")[0]}.</h1>
        <p>A little clarity today. A stronger foundation tomorrow.</p>
      </div>
      <Resource state={state}>
        {([progress, history, tree]) => {
          const concepts = flattenTree(tree);
          const recommended = concepts.find(
            (c) => c.concept_id === progress.recommendation?.concept_id,
          );
          const weak = [...progress.concepts]
            .filter((c) => c.eligible_attempts > 0 && c.mastery_score < 0.7)
            .sort((a, b) => a.mastery_score - b.mastery_score)
            .slice(0, 6);
          const candidates = progress.concepts.filter(
            (c) => c.status === "mastery_candidate",
          ).length;
          return (
            <>
              <section className="hero-banner">
                <div>
                  <p className="eyebrow">YOUR NEXT BEST STEP</p>
                  <h2>
                    {recommended?.name || "Let’s find your starting point."}
                  </h2>
                  <p>
                    {recommended
                      ? recommended.path.join(" / ")
                      : "Begin a diagnostic to build your first evidence profile."}
                  </p>
                  <div className="actions">
                    <StartButton>Adaptive Diagnostic</StartButton>
                    <StartButton
                      topicId={progress.recommendation?.topic_id}
                      disabled={!progress.recommendation}
                      secondary
                    >
                      Adaptive Topic Practice
                    </StartButton>
                    <StartButton mode="control_static" secondary>
                      Control Static Baseline
                    </StartButton>
                  </div>
                </div>
                <div className="banner-mark" aria-hidden="true">
                  a<span>↗</span>
                </div>
              </section>
              <div className="grid four kpis">
                {[
                  [
                    "Concepts assessed",
                    progress.summary.concepts_assessed,
                    "Your evidence footprint",
                  ],
                  [
                    "Overall accuracy",
                    percent(progress.summary.accuracy),
                    "Across eligible analyses",
                  ],
                  [
                    "Candidate misconceptions",
                    progress.recurring_candidate_misconceptions.length,
                    "Patterns to investigate",
                  ],
                  [
                    "Mastered / candidates",
                    `${progress.summary.concepts_mastered} / ${candidates}`,
                    "Confirmed / awaiting confirmation",
                  ],
                ].map(([label, value, note]) => (
                  <article className="card kpi" key={label}>
                    <p>
                      {label}
                      <ArrowUpRight size={15} />
                    </p>
                    <strong>{value}</strong>
                    <small>{note}</small>
                  </article>
                ))}
              </div>
              <div className="grid two">
                <section className="card">
                  <div className="section-heading">
                    <h2>Room to grow</h2>
                    <Link to="/progress">All progress ↗</Link>
                  </div>
                  <p className="muted">Your weakest and developing concepts.</p>
                  {weak.length ? (
                    weak.map((m) => (
                      <div className="concept-row" key={m.concept_id}>
                        <div>
                          <Link to={`/roadmap?concept=${m.concept_id}`}>
                            {concepts.find((c) => c.concept_id === m.concept_id)
                              ?.name || m.concept_id}
                          </Link>
                          <div className="row-meta">
                            <span>{statusLabel(m.status)}</span>
                            <span>{percent(m.mastery_score)}</span>
                          </div>
                          <Meter value={m.mastery_score} />
                        </div>
                        <StartButton conceptId={m.concept_id} secondary />
                      </div>
                    ))
                  ) : (
                    <div className="empty">
                      No developing concepts yet.
                      <br />
                      Start a diagnostic to discover your next focus.
                    </div>
                  )}
                </section>
                <section className="card">
                  <div className="section-heading">
                    <h2>Recent attempts</h2>
                    <Link to="/history">View history ↗</Link>
                  </div>
                  {history.items.length ? (
                    history.items.map((a) => (
                      <Link
                        className="attempt-feed"
                        key={a.attempt_id}
                        to={`/history?attempt=${a.attempt_id}`}
                      >
                        <div>
                          <h3>{a.question_title}</h3>
                          <Verdict value={a.correctness} />
                        </div>
                        <p>
                          {new Date(a.submitted_at).toLocaleDateString()} ·{" "}
                          {a.candidate_misconceptions
                            .map((c) => c.misconception_id)
                            .join(", ") || "No candidate assigned"}
                        </p>
                        <code>
                          {a.reason_codes.map(reasonLabel).join(" · ") || "Awaiting decision"}
                        </code>
                      </Link>
                    ))
                  ) : (
                    <div className="empty">
                      Your learning story starts with your first attempt.
                    </div>
                  )}
                </section>
              </div>
            </>
          );
        }}
      </Resource>
    </>
  );
}
