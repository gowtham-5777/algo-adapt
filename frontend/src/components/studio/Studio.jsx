import { useEffect, useRef, useState } from "react";
import { useAuth } from "../../context/contexts";
import { api } from "../../services/api";
import StudioHeader from "./StudioHeader";
import ProblemPane from "./ProblemPane";
import HintsPane from "./HintsPane";
import SolutionsPane from "./SolutionsPane";
import AnswerPane from "./AnswerPane";
import { isCodeQuestion, templates } from "./helpers";
import FeedbackDrawer, { CompleteSummary } from "./FeedbackDrawer";

function read(key) { try { return JSON.parse(sessionStorage.getItem(key)); } catch { return null; } }
function save(key, value) { try { sessionStorage.setItem(key, JSON.stringify(value)); } catch { /* Studio still works when browser storage is disabled. */ } }
function fresh(question, decision, number) {
  return { question, decision, number, language: "python", drafts: { ...templates }, text: "", reasoning: "", hints: 0, revealed: false, started: Date.now(), key: crypto.randomUUID(), payload: null, result: null };
}
export default function Studio({ initial }) {
  const { user } = useAuth();
  const storageKey = `algoadapt:studio:${user.id}:${initial.assessment.assessment_id}`;
  const [slot, setSlot] = useState(() => {
    const cached = read(storageKey);
    const currentId = initial.current_question?.question_id;
    if (!initial.pending && cached?.question && cached.key && (cached.result?.attempt?.attempt_number === initial.attempt_count && (cached.result?.next_question?.question_id || null) === (currentId || null) || !cached.result && cached.question.question_id === currentId)) return cached;
    const state = fresh(initial.current_question, initial.decision, (initial.attempt_count || 0) + 1);
    if (initial.pending) {
      const attempt = initial.pending.attempt;
      Object.assign(state, { result: initial.pending, number: attempt.attempt_number, language: attempt.selected_language || "python", text: attempt.submitted_answer, reasoning: attempt.reasoning_text || "", hints: attempt.hint_level, revealed: attempt.solution_revealed, drafts: { ...templates, [attempt.selected_language || "python"]: attempt.submitted_answer } });
    }
    return state;
  });
  const [scores, setScores] = useState([]);
  const [sessionStarted] = useState(() => Date.now());
  const recordScore = (result) => setScores((previous) => previous.some((s) => s.id === result.attempt.attempt_id) ? previous : [...previous, { id: result.attempt.attempt_id, score: result.analysis.correctness_score }]);
  if (!slot.question) return <div className="assessment-studio"><CompleteSummary count={initial.attempt_count || 0} /></div>;
  return <QuestionSlot key={slot.key} seed={slot} assessment={initial.assessment} storageKey={storageKey} recordScore={recordScore} scores={scores.map((s) => s.score)} sessionStarted={sessionStarted} onContinue={(result) => {
    const next = fresh(result.next_question, result.next_decision, result.attempt.attempt_number + 1);
    save(storageKey, next); setSlot(next);
  }} />;
}
function QuestionSlot({ seed, assessment, storageKey, onContinue, recordScore, scores, sessionStarted }) {
  const [state, setState] = useState(seed), [tab, setTab] = useState("problem"), [busy, setBusy] = useState(false), [error, setError] = useState(null), [clock, setClock] = useState(() => Date.now());
  const [solutions, setSolutions] = useState(null), [solutionError, setSolutionError] = useState(null), [solutionRevision, setSolutionRevision] = useState(0);
  const running = useRef(false), mounted = useRef(true), feedbackRef = useRef(null), leftRef = useRef(null);
  const q = state.question, result = state.result, payload = state.payload;
  const locked = busy || !!payload || !!result;
  const unlocked = state.revealed || !!result;
  const answer = isCodeQuestion(q) ? state.drafts[state.language] : state.text;
  const elapsed = Math.floor(result?.attempt.elapsed_seconds ?? payload?.elapsed_seconds ?? Math.max(0, (clock - state.started) / 1000));
  function change(patch) { setState((previous) => ({ ...previous, ...patch })); }
  function setAnswer(value) { setState((previous) => isCodeQuestion(q) ? { ...previous, drafts: { ...previous.drafts, [previous.language]: value } } : { ...previous, text: value }); }
  useEffect(() => { save(storageKey, state); }, [storageKey, state]);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { if (locked) return; const timer = setInterval(() => setClock(Date.now()), 1000); return () => clearInterval(timer); }, [locked]);
  useEffect(() => {
    if (!unlocked) return;
    const controller = new AbortController();
    api(`/questions/${encodeURIComponent(q.question_id)}/solutions`, { signal: controller.signal }).then((data) => { if (!controller.signal.aborted) setSolutions(data); }).catch((e) => { if (!controller.signal.aborted) setSolutionError(e); });
    return () => controller.abort();
  }, [unlocked, q.question_id, solutionRevision]);
  useEffect(() => { if (result) feedbackRef.current?.focus({ preventScroll: false }); }, [result]);
  async function request(kind) {
    if (running.current) return;
    running.current = true; setBusy(true); setError(null);
    const body = payload || { assessment_id: assessment.assessment_id, question_id: q.question_id, response_type: isCodeQuestion(q) ? "code" : q.question_type === "mcq" ? "mcq" : "text", submitted_answer: answer, reasoning_text: state.reasoning || null, selected_language: isCodeQuestion(q) ? state.language : null, hint_level: state.hints, solution_revealed: state.revealed, elapsed_seconds: Math.max(0, Math.floor((Date.now() - state.started) / 1000)), idempotency_key: state.key };
    // Freeze the exact payload before transport: ambiguous network failures replay it unchanged.
    if (kind === "submit") { const next = { ...state, payload: body }; save(storageKey, next); setState(next); }
    try {
      const path = kind === "submit" ? "/attempts" : `/attempts/${encodeURIComponent(result.attempt.attempt_id)}${kind === "retry" ? "/retry" : ""}`;
      const data = await api(path, kind === "refresh" ? {} : { method: "POST", ...(kind === "submit" ? { body } : {}) });
      if (!mounted.current) return;
      setState((previous) => { const next = { ...previous, result: data }; save(storageKey, next); return next; });
      if (data.attempt.status === "complete" && data.analysis) recordScore(data);
    } catch (e) { if (mounted.current) setError(e); }
    finally { running.current = false; if (mounted.current) setBusy(false); }
  }
  function selectTab(next) { setTab(next); }
  const hasAnswer = answer.trim() && (!isCodeQuestion(q) || answer.trim() !== templates[state.language].trim());
  return <div className="assessment-studio">
    <StudioHeader question={q} mode={assessment.mode} decision={state.decision} elapsed={elapsed} hints={state.hints} number={result?.attempt.attempt_number || state.number} />
    <div className="studio-split">
      <section className="studio-pane studio-left" ref={leftRef} aria-label="Question resources"><div className="studio-tabs" role="tablist" aria-label="Question resources">{[["problem", "Problem"], ["hints", `Hints (${state.hints}/2)`], ["solutions", "Solutions & Approaches"]].map(([id, label], index, entries) => <button key={id} role="tab" id={`tab-${id}`} aria-controls={`panel-${id}`} aria-selected={tab === id} tabIndex={tab === id ? 0 : -1} onClick={() => selectTab(id)} onKeyDown={(event) => { if (["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) { event.preventDefault(); const next = event.key === "Home" ? 0 : event.key === "End" ? 2 : (index + (event.key === "ArrowRight" ? 1 : 2)) % 3; setTab(entries[next][0]); document.getElementById(`tab-${entries[next][0]}`).focus(); } }}>{label}</button>)}</div>
        <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`} tabIndex={0}>
          {tab === "problem" && <ProblemPane question={q} />}
          {tab === "hints" && <HintsPane question={q} level={state.hints} onReveal={() => change({ hints: Math.min(2, state.hints + 1) })} locked={locked} nextHint={assessment.mode === "adaptive" ? result?.analysis?.next_hint : null} />}
          {tab === "solutions" && <SolutionsPane unlocked={unlocked} onReveal={() => { const next = { ...state, revealed: true }; save(storageKey, next); setState(next); }} data={solutions} error={solutionError} onRetry={() => { setSolutionError(null); setSolutionRevision((n) => n + 1); }} locked={locked} />}
        </div>
      </section>
      <section className="studio-pane studio-right" aria-label="Answer and analysis">
        <AnswerPane question={q} answer={answer} setAnswer={setAnswer} reasoning={state.reasoning} setReasoning={(reasoning) => change({ reasoning })} language={state.language} setLanguage={(language) => change({ language })} locked={locked} />
        {error && <div className="studio-terminal" role="alert"><strong>Request could not be completed.</strong><p>{error.message}</p>{payload && !result && <p>Your exact response is locked for safe replay. Retry submission to check whether it was saved; the same idempotency key will be reused.</p>}</div>}
        {busy && <div className="studio-terminal" role="status"><strong>Waiting for the server…</strong><p>Persisting attempt → Analyzing with Groq → Updating Beta-Bernoulli mastery → Selecting next step…</p><small>This is the server workflow; live stage updates are not available.</small></div>}
        {!result && <footer className="studio-submit"><small>{payload ? "Replay preserves your original response and elapsed time." : "Take your time. Explain the why."}</small><button className="primary" disabled={busy || !hasAnswer || answer.length > 100000} onClick={() => request("submit")}>{busy ? "Analyzing…" : payload ? "Retry Submission" : "Submit Response"}</button></footer>}
        {result && <div ref={feedbackRef} tabIndex={-1}><FeedbackDrawer result={result} mode={assessment.mode} busy={busy} onRetry={() => request("retry")} onRefresh={() => request("refresh")} onSolutions={() => { setTab("solutions"); leftRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }); requestAnimationFrame(() => document.getElementById("tab-solutions")?.focus({ preventScroll: true })); }} onContinue={() => onContinue(result)} count={result.attempt.attempt_number} scores={scores} elapsed={Math.floor((clock - sessionStarted) / 1000)} /></div>}
      </section>
    </div>
  </div>;
}
