import { pathText } from "../../lib/data";
export default function HintsPane({ question, level, onReveal, locked, nextHint }) {
  const concept = pathText(question.concept_path) || "this concept";
  const guidance = [`For ${concept}, first state what must remain true at each step. Work through the smallest example by hand before choosing your approach.`, `Use that invariant to check the boundary cases for ${concept}. Explain when each state changes, why the process terminates, and the time and space it requires.`];
  return <div className="studio-pane-content"><p className="eyebrow">A NUDGE, NOT THE ANSWER</p><h2>Make the next connection.</h2><p>The question API withholds pre-submission hints. These are general strategy prompts based on the concept path, not reference solutions.</p>
    {guidance.map((hint, index) => <section className="studio-card" key={index}><h3>Hint {index + 1}</h3><p>{level > index ? hint : "Reveal the next hint when you need a little direction."}</p></section>)}
    <button disabled={locked || level >= 2} onClick={onReveal}>{level >= 2 ? "Both hints revealed" : `Reveal hint ${level + 1}`}</button><p className="studio-help">0 hints = 1.0× weight · 1 hint = 0.85× weight · 2+ hints = 0.70× weight.</p>
    {nextHint && <section className="studio-card"><h3>Analysis follow-up</h3><p>{nextHint}</p></section>}</div>;
}
