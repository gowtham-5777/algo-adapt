import { useState } from "react";
import { TestCases } from "./ProblemPane";
import { WarmCode } from "./WarmCode";
import { languages } from "./helpers";
export default function SolutionsPane({ unlocked, onReveal, data, error, onRetry, locked }) {
  const [confirm, setConfirm] = useState(false), [approachIndex, setApproachIndex] = useState(0), [language, setLanguage] = useState("python"), [copyStatus, setCopyStatus] = useState("");
  if (!unlocked) return <div className="studio-pane-content"><section className="studio-lock studio-card"><p className="eyebrow">REFERENCE EDITORIAL</p><h2>A little space to think.</h2><p>Try your own approach first. Reference solutions unlock automatically after your submission is saved.</p><p>Revealing solutions before submitting sets this attempt’s mastery weight to 0.0.</p>
    {confirm ? <div role="group" aria-label="Confirm solution reveal"><p>Reveal all approaches and accept zero evidence weight for this attempt?</p><div className="studio-row"><button className="primary" disabled={locked} onClick={onReveal}>Confirm Reveal Solutions</button><button onClick={() => setConfirm(false)}>Keep thinking</button></div></div> : <button className="primary" disabled={locked} onClick={() => setConfirm(true)}>Reveal Reference Solutions</button>}</section></div>;
  if (error) return <div className="studio-pane-content" role="alert"><p>{error.message}</p><button onClick={onRetry}>Reload solutions</button></div>;
  if (!data) return <p className="studio-pane-content" role="status">Loading reference approaches…</p>;
  const approach = data.approaches[approachIndex], solution = approach?.solutions.find((s) => s.language === language);
  async function copy() { try { await navigator.clipboard.writeText(solution.code); setCopyStatus("Copied"); } catch { setCopyStatus("Copy unavailable. Select the code to copy manually."); } }
  return <div className="studio-pane-content"><p className="eyebrow">REFERENCE EDITORIAL / UNLOCKED</p><h2>Many routes. One understanding.</h2>
    <div className="studio-row">{data.approaches.map((a, i) => <button key={a.id} aria-pressed={i === approachIndex} onClick={() => { setApproachIndex(i); setCopyStatus(""); }}>Approach {a.approach_order}: {a.approach_name}</button>)}</div>
    {approach ? <><h3 className="studio-spaced">{approach.approach_name}</h3><p>{approach.intuition}</p><div className="studio-row"><span className="studio-tag">Time: {approach.time_complexity}</span><span className="studio-tag">Space: {approach.space_complexity}</span></div>
      <div className="studio-row studio-spaced">{Object.entries(languages).map(([key, label]) => <button key={key} aria-pressed={key === language} onClick={() => { setLanguage(key); setCopyStatus(""); }}>{label}</button>)}</div>
      {solution ? <><div className="studio-row studio-spaced"><span className="studio-tag">validation_status: {solution.validation_status}</span><button onClick={copy}>Copy Code</button><small role="status">{copyStatus}</small></div><WarmCode code={solution.code} /></> : <p>No {languages[language]} reference is available for this approach.</p>}
    </> : <p>No reference approaches are available for this question.</p>}<h3 className="studio-spaced">All test cases</h3><TestCases cases={data.test_cases} unlocked /></div>;
}
