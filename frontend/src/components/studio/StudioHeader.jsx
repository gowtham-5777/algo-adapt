import { Link } from "react-router-dom";
import { pathText, types, reasonLabel } from "../../lib/data";
const explanations = {
  REMEDIATE_MISCONCEPTION: "Review the concept gap highlighted in your last answer.",
  CLARIFY_REASONING: "Explain your thinking to help identify where you need support.",
  REVISIT_PREREQUISITE: "Strengthen a foundation skill before moving forward.",
  PRACTICE_CONCEPT: "Build evidence and strengthen understanding of this concept.",
  TRANSFER_PRACTICE: "Apply your understanding to another question as your concept mastery grows.",
  INCREASE_DIFFICULTY: "Try a more demanding problem to build on your progress.",
  CHALLENGE_REVIEW: "Review this concept at a higher level of challenge.",
  CONTROL_FIXED_NEXT: "Continue through the standard practice sequence.",
};
export function DecisionPill({ decision }) {
  if (!decision) return <span className="studio-tag">Decision unavailable</span>;
  return <details className="studio-decision"><summary>{reasonLabel(decision.reason_code)} ⓘ</summary><div className="studio-popover">
    <strong>Why this question?</strong><p>{explanations[decision.reason_code] || "Keep building your understanding with another practice problem."}</p>
    </div></details>;
}
export default function StudioHeader({ question, mode, decision, elapsed, hints, number }) {
  return <header className="studio-topbar">
    <div className="studio-header-left"><Link to="/dashboard">← Exit</Link><span className="studio-path" title={pathText(question.concept_path)}>{pathText(question.concept_path)}</span><span className="studio-tag">{question.difficulty}</span><span className="studio-tag">{types[question.question_type]}</span></div>
    <div className="studio-header-center"><span className="studio-tag">{mode === "control_static" ? "Control Static" : "Adaptive AI"}</span><DecisionPill decision={decision} /></div>
    <div className="studio-header-right"><time aria-label="Elapsed time">{String(Math.floor(elapsed / 60)).padStart(2, "0")}:{String(elapsed % 60).padStart(2, "0")}</time><span>Hints: {hints}</span><span>Attempt #{number}</span></div>
  </header>;
}
