import { Link } from "react-router-dom";
import { pretty } from "../../lib/data";
import { DecisionPill } from "./StudioHeader";
const pct = (value) => `${Math.round(value * 100)}%`;
export function CompleteSummary({ count, scores = [], elapsed = 0 }) {
  return <section className="studio-complete studio-card"><p className="eyebrow">SESSION COMPLETE</p><h2>Good work. Let it settle.</h2><p>You've completed all available problems in this session.</p><div className="studio-row"><span className="studio-tag">{count} saved attempts</span>{scores.length > 0 && <span className="studio-tag">{pct(scores.reduce((a, b) => a + b, 0) / scores.length)} mean score · {scores.length} analyzed here</span>}<span className="studio-tag">{Math.floor(elapsed / 60)}m {elapsed % 60}s in this visit</span></div><div className="studio-row studio-spaced"><Link className="button primary" to="/dashboard">Dashboard</Link><Link className="button" to="/progress">View progress</Link><Link className="button" to="/roadmap">Explore roadmap</Link></div></section>;
}
export default function FeedbackDrawer({ result, mode, busy, onRetry, onRefresh, onSolutions, onContinue, count, scores, elapsed }) {
  const a = result.analysis, control = mode === "control_static";
  const complete = result.attempt.status === "complete" && !!a;
  if (!complete) {
    const failed = result.retryable === true || result.attempt.status === "analysis_failed";
    return <section className="studio-feedback" aria-label="Analysis recovery"><div className="studio-diagnosis warn" role="status"><h2>{failed ? "Your attempt is safely saved." : "Your saved attempt is awaiting analysis."}</h2><p>{failed ? "AI analysis failed, timed out, or returned invalid output. Mastery was NOT modified." : "Analysis has not completed. Check its status before continuing."}</p>{failed ? <button className="primary" disabled={busy} onClick={onRetry}>Retry AI Analysis</button> : <button className="primary" disabled={busy} onClick={onRefresh}>Check Analysis Status</button>}</div></section>;
  }
  const candidates = (a.candidate_misconceptions || a.candidate_misconceptions_json || []).filter((c) => c.confidence >= .55 && (c.confidence < .8 || c.supporting_evidence?.some((s) => s.trim()))).sort((x, y) => y.confidence - x.confidence);
  const candidate = !a.insufficient_evidence && candidates[0];
  const clean = a.correctness === "correct" && !candidate;
  const tone = a.correctness === "correct" ? "pass" : a.correctness === "incorrect" ? "fail" : "warn";
  return <section className="studio-feedback" aria-label="Analysis feedback"><p className="eyebrow">RESPONSE ANALYSIS</p><div className="studio-row"><span className={`studio-verdict ${tone}`}>{pretty(a.correctness)}</span><strong>{pct(a.correctness_score)}</strong>{!control && a.detected_approach && <span className="studio-tag">Detected Approach: {a.detected_approach}</span>}</div>
    {control ? <section className="studio-card studio-spaced"><h3>Standard Practice Mode</h3><p>{result.feedback_displayed}</p><small>Showing correctness and solution guidance.</small></section> : <section className={`studio-diagnosis ${candidate ? candidate.confidence >= .8 ? "fail" : "warn" : clean ? "pass" : "abstain"}`}>
      <h3>{candidate ? candidate.confidence >= .8 ? "Concept Gap Identified" : "Possible Concept Gap — Double-Check" : clean ? "Strong Reasoning — No Gaps Detected" : "Need a Bit More Context"}</h3>
      {candidate ? <>{candidate.label && <h4 className="studio-misconception-label">{candidate.label}</h4>}<label className="studio-confidence">Confidence {pct(candidate.confidence)}<progress value={candidate.confidence} max="1" /></label>{(candidate.supporting_evidence || []).map((quote, i) => <blockquote className="studio-terminal" key={i}>“{quote}”</blockquote>)}</> : !clean && <p>Add a short note on your reasoning next time so AlgoAdapt can pinpoint where your logic diverged.</p>}
      <p className="preserve">{result.feedback_displayed || a.selected_feedback || a.neutral_feedback}</p>{a.next_hint && <p><strong>Next hint: </strong>{a.next_hint}</p>}
      {!!a.evidence_json?.length && <details><summary>Inspect diagnostic evidence</summary>{a.evidence_json.map((e, i) => <blockquote className="studio-terminal" key={i}><code>{e.reference}</code><p>{e.observation}</p></blockquote>)}</details>}
    </section>}
    <div className="studio-next"><DecisionPill decision={result.next_decision} /><button onClick={onSolutions}>View All Approaches (Py / Java / C++)</button>{result.next_question && <button className="primary" onClick={onContinue}>Continue to Next Question →</button>}</div>
    {!result.next_question && <CompleteSummary count={count} scores={scores} elapsed={elapsed} />}
  </section>;
}
