import { Link } from "react-router-dom";
import { ThemeToggle } from "../ui";
import { pathText, types, pretty } from "../../lib/data";
const explanations = {
  REMEDIATE_MISCONCEPTION: "Practice targets a validated high-confidence misconception candidate from your previous response.",
  CLARIFY_REASONING: "More reasoning is needed to distinguish a possible misconception from insufficient evidence.",
  REVISIT_PREREQUISITE: "The controller selected an available prerequisite whose mastery is below 70%.",
  PRACTICE_CONCEPT: "Build evidence and strengthen understanding of this concept.",
  TRANSFER_PRACTICE: "Apply your understanding to another question as your concept mastery grows.",
  INCREASE_DIFFICULTY: "The controller has selected a more demanding practice step.",
  CHALLENGE_REVIEW: "Review this concept at a higher level of challenge.",
  CONTROL_FIXED_NEXT: "The next unseen approved question is selected in question ID order, with correctness-only feedback.",
};
export function DecisionPill({ decision }) {
  if (!decision) return <span className="studio-tag">Decision unavailable</span>;
  return <details className="studio-decision"><summary><code>{decision.reason_code}</code> ⓘ</summary><div className="studio-popover">
    <strong>Why this question?</strong><p>{explanations[decision.reason_code] || "Selected by the deterministic Python controller."}</p>
    {decision.reason_code !== "CONTROL_FIXED_NEXT" && <p>Ranking: 45% concept need · 25% difficulty fit · 20% pattern diversity · 10% recency novelty. Ties use question ID.</p>}
    {Object.entries(decision.score_breakdown_json || {}).map(([key, value]) => <div key={key}>{pretty(key)}: <code>{Number(value).toFixed(3)}</code></div>)}
    <small>Policy: {decision.policy_version}</small></div></details>;
}
export default function StudioHeader({ question, mode, decision, elapsed, hints, number }) {
  return <header className="studio-topbar">
    <div className="studio-header-left"><Link to="/dashboard">← Exit</Link><span className="studio-path" title={pathText(question.concept_path)}>{pathText(question.concept_path)}</span><span className="studio-tag">{question.difficulty}</span><span className="studio-tag">{types[question.question_type]}</span></div>
    <div className="studio-header-center"><span className="studio-tag">{mode === "control_static" ? "Control Static" : "Adaptive AI"}</span><DecisionPill decision={decision} /></div>
    <div className="studio-header-right"><time aria-label="Elapsed time">{String(Math.floor(elapsed / 60)).padStart(2, "0")}:{String(elapsed % 60).padStart(2, "0")}</time><span>Hints: {hints}</span><ThemeToggle /><span>Attempt #{number}</span></div>
  </header>;
}
