import { Link } from "react-router-dom";
import { pretty } from "../../lib/data";
import { DecisionPill } from "./StudioHeader";
const pct = (value) => `${Math.round(value * 100)}%`;
const num = (value) => value == null ? "Not reported" : Number(value).toFixed(2);
export function CompleteSummary({ count, scores = [], elapsed = 0 }) {
  return <section className="studio-complete studio-card"><p className="eyebrow">SESSION COMPLETE</p><h2>Good work. Let it settle.</h2><p>The controller returned no next question for this session.</p><div className="studio-row"><span className="studio-tag">{count} saved attempts</span>{scores.length > 0 && <span className="studio-tag">{pct(scores.reduce((a, b) => a + b, 0) / scores.length)} mean score · {scores.length} analyzed here</span>}<span className="studio-tag">{Math.floor(elapsed / 60)}m {elapsed % 60}s in this visit</span></div><div className="studio-row studio-spaced"><Link className="button primary" to="/dashboard">Dashboard</Link><Link className="button" to="/progress">View progress</Link><Link className="button" to="/roadmap">Explore roadmap</Link></div></section>;
}
function MasteryCard({ result, control }) {
  const update = result.mastery_update;
  if (!update) return <section className="studio-card"><h3>Beta-Bernoulli mastery</h3><p>No mastery update was returned.</p></section>;
  const { before, after } = update;
  const delta = (after.mastery_score - before.mastery_score) * 100;
  return <section className="studio-card"><div className="studio-row"><h3>Beta-Bernoulli mastery</h3><span className="studio-tag">{pretty(after.status)}</span></div><div className="studio-mastery-numbers"><strong>{pct(before.mastery_score)} → {pct(after.mastery_score)}</strong><span>{delta >= 0 ? "+" : ""}{delta.toFixed(1)} percentage points</span></div>
    {[['Before', before], ['After', after]].map(([label, m]) => <div key={label} className="studio-mastery-row"><span>{label}</span><progress aria-label={`${label} mastery`} value={m.mastery_score} max="1" /><span>{pct(m.mastery_score)}</span></div>)}
    <dl className="studio-metrics">{[["α", "alpha"], ["β", "beta"], ["N_eff", "effective_evidence"]].map(([label, key]) => <div key={key}><dt>{label}</dt><dd>{num(before[key] ?? (before.status === "not_assessed" && key !== "effective_evidence" ? 2 : null))} → {num(after[key] ?? (after.status === "not_assessed" && key !== "effective_evidence" ? 2 : null))}</dd></div>)}</dl>
    {result.analysis?.insufficient_evidence ? <p>Mastery unchanged: insufficient evidence. This attempt was excluded from mastery updates.</p> : result.attempt.solution_revealed ? <p>Solutions were revealed before submission: this attempt contributes 0.0 weight. The backend can still recalculate the recency weights of earlier eligible attempts.</p> : <p>{after.eligible_attempts} eligible attempts · latest 10 eligible attempts · prior α = 2, β = 2.{control && " Diagnosis eligibility is withheld in control mode."}</p>}
  </section>;
}
export default function FeedbackDrawer({ result, mode, busy, onRetry, onRefresh, onSolutions, onContinue, count, scores, elapsed }) {
  const a = result.analysis, control = mode === "control_static";
  const complete = result.attempt.status === "complete" && !!a;
  if (!complete) {
    const failed = result.retryable === true || result.attempt.status === "analysis_failed";
    return <section className="studio-feedback" aria-label="Analysis recovery"><div className="studio-diagnosis warn" role="status"><h2>{failed ? "Your attempt is safely saved." : "Your saved attempt is awaiting analysis."}</h2><p>{failed ? "AI analysis failed, timed out, or returned invalid output. Mastery was NOT modified." : "Analysis has not completed. Check its status before continuing."}</p>{failed ? <button className="primary" disabled={busy} onClick={onRetry}>Retry AI Analysis</button> : <button className="primary" disabled={busy} onClick={onRefresh}>Check Analysis Status</button>}</div><div className="studio-terminal"><code>execution_status: {result.attempt.execution_status} · status: {result.attempt.status}</code></div></section>;
  }
  const candidates = (a.candidate_misconceptions || a.candidate_misconceptions_json || []).filter((c) => c.confidence >= .55 && (c.confidence < .8 || c.supporting_evidence?.some((s) => s.trim()))).sort((x, y) => y.confidence - x.confidence);
  const candidate = !a.insufficient_evidence && candidates[0];
  const clean = a.correctness === "correct" && !candidate;
  const tone = a.correctness === "correct" ? "pass" : a.correctness === "incorrect" ? "fail" : "warn";
  return <section className="studio-feedback" aria-label="Analysis feedback"><p className="eyebrow">RESPONSE ANALYSIS</p><div className="studio-row"><span className={`studio-verdict ${tone}`}>{pretty(a.correctness)}</span><strong>{pct(a.correctness_score)}</strong>{!control && a.detected_approach && <span className="studio-tag">Detected Approach: {a.detected_approach}</span>}</div>
    {control ? <section className="studio-card studio-spaced"><h3>Control Baseline (Correctness-Only)</h3><p>{result.feedback_displayed}</p><small>Misconception remediation is disabled in control mode.</small></section> : <section className={`studio-diagnosis ${candidate ? candidate.confidence >= .8 ? "fail" : "warn" : clean ? "pass" : "abstain"}`}>
      <h3>{candidate ? candidate.confidence >= .8 ? "High-Confidence Misconception Candidate" : "Possible Misconception — Clarifying Follow-Up" : clean ? "Clean Reasoning — No Misconceptions Detected" : "Insufficient Evidence — Responsible Abstention"}</h3>
      {candidate ? <>{candidate.label && <h4 className="studio-misconception-label">{candidate.label}</h4>}<code className="studio-tag">{candidate.misconception_id}</code><label className="studio-confidence">Confidence {pct(candidate.confidence)}<progress value={candidate.confidence} max="1" /></label>{(candidate.supporting_evidence || []).map((quote, i) => <blockquote className="studio-terminal" key={i}>“{quote}”</blockquote>)}</> : !clean && <p>No validated candidate meets the evidence and confidence policy. No misconception was forced.</p>}
      <p className="preserve">{result.feedback_displayed || a.selected_feedback || a.neutral_feedback}</p>{a.next_hint && <p><strong>Next hint: </strong>{a.next_hint}</p>}
      {!!a.evidence_json?.length && <details><summary>Inspect diagnostic evidence</summary>{a.evidence_json.map((e, i) => <blockquote className="studio-terminal" key={i}><code>{e.reference}</code><p>{e.observation}</p></blockquote>)}</details>}
    </section>}
    <MasteryCard result={result} control={control} />
    <div className="studio-terminal studio-audit"><code>execution_status: {result.attempt.execution_status} · model_id: {a.model_id ?? "not reported"} · latency_ms: {a.latency_ms != null ? `${a.latency_ms} ms` : "not reported"} · tokens: {a.prompt_tokens != null && a.completion_tokens != null ? `${a.prompt_tokens} prompt + ${a.completion_tokens} completion tokens` : "not reported"}</code><p><code>rejected_misconception_ids: {control ? "withheld in control mode" : JSON.stringify(a.rejected_misconception_ids_json || [])}</code></p></div>
    <div className="studio-next"><DecisionPill decision={result.next_decision} /><button onClick={onSolutions}>View All Approaches (Py / Java / C++)</button>{result.next_question && <button className="primary" onClick={onContinue}>Continue to Next Question →</button>}</div>
    {!result.next_question && <CompleteSummary count={count} scores={scores} elapsed={elapsed} />}
  </section>;
}
