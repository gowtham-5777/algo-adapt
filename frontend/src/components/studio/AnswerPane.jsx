import { useEffect, useState } from "react";
import Editor, { loader } from "@monaco-editor/react";
import { useTheme } from "../../context/contexts";
import { registerAlgoAdaptMonacoThemes } from "../../styles/monacoThemes";
import { languages, isCodeQuestion, templates, optionEntries } from "./helpers";
loader.config({ paths: { vs: `${import.meta.env.BASE_URL}monaco/vs` } });
export default function AnswerPane({ question, answer, setAnswer, reasoning, setReasoning, language, setLanguage, locked }) {
  const { theme } = useTheme();
  const [fontSize, setFontSize] = useState(14), [mono, setMono] = useState(question.question_type === "code_tracing"), [reset, setReset] = useState(false);
  const options = optionEntries(question.options);
  useEffect(() => {
    if (question.question_type !== "mcq" || locked) return;
    function keydown(event) {
      if (event.ctrlKey || event.altKey || event.metaKey || event.target.closest("input, textarea, select, button, [contenteditable='true'], [role='textbox']")) return;
      const index = Number(event.key) - 1;
      if (/^[1-4]$/.test(event.key) && options[index]) { event.preventDefault(); setAnswer(options[index].key); }
    }
    window.addEventListener("keydown", keydown);
    return () => window.removeEventListener("keydown", keydown);
  }, [question.question_type, options, locked, setAnswer]);
  return <section className="studio-answer" aria-label="Your response">
    <div className="studio-editor-toolbar"><strong>{locked ? "Your submitted response" : "Your response"}</strong>
      {isCodeQuestion(question) ? <div className="studio-row"><label>Language <select aria-label="Code language" disabled={locked} value={language} onChange={(e) => setLanguage(e.target.value)}>{Object.entries(languages).map(([key, label]) => <option value={key} key={key}>{label}</option>)}</select></label><button aria-label="Decrease editor font size" disabled={fontSize <= 11} onClick={() => setFontSize((n) => n - 1)}>−</button><span>{fontSize}px</span><button aria-label="Increase editor font size" disabled={fontSize >= 24} onClick={() => setFontSize((n) => n + 1)}>+</button><button disabled={locked} onClick={() => setReset(true)}>Reset Template</button></div> : question.question_type !== "mcq" && <button aria-pressed={mono} onClick={() => setMono(!mono)}>Monospace</button>}
    </div>
    {reset && <div className="studio-terminal"><p>Replace your current {languages[language]} draft with the starter comment?</p><button disabled={locked} onClick={() => { setAnswer(templates[language]); setReset(false); }}>Reset draft</button> <button onClick={() => setReset(false)}>Cancel</button></div>}
    {isCodeQuestion(question) ? <Editor height="360px" language={language} value={answer} onChange={(value) => setAnswer(value || "")} beforeMount={registerAlgoAdaptMonacoThemes} theme={theme === "dark" ? "algoadapt-roasted-espresso" : "algoadapt-warm-paper"} loading={<p role="status">Loading code editor…</p>} options={{ readOnly: locked, fontFamily: "JetBrains Mono, monospace", fontSize, minimap: { enabled: false }, automaticLayout: true, scrollBeyondLastLine: false, padding: { top: 20 }, wordWrap: "on", ariaLabel: "Code response", tabSize: 4 }} /> : question.question_type === "mcq" ? <fieldset className="studio-options" disabled={locked}><legend>Choose one answer <small>Keyboard shortcuts: 1–4</small></legend>{options.map((option, i) => <label className={`studio-option ${answer === option.key ? "selected" : ""}`} key={option.key}><input type="radio" name={`answer-${question.question_id}`} value={option.key} checked={answer === option.key} onChange={() => setAnswer(option.key)} /><span className="studio-option-key">{option.key}</span><span>{option.text}</span><kbd>{i + 1}</kbd></label>)}</fieldset> : <div className="studio-written"><label htmlFor="written-answer">{question.question_type === "code_tracing" ? "Trace the code and give its output" : "Your answer"}</label><textarea id="written-answer" className={mono ? "studio-mono" : ""} value={answer} onChange={(e) => setAnswer(e.target.value)} readOnly={locked} maxLength={100000} rows={10} placeholder="Walk through your answer…" /><small>{answer.length.toLocaleString()} / 100,000 characters</small></div>}
    <div className="studio-reasoning"><label htmlFor="reasoning">Explain your reasoning <span>(1–3 sentences — recommended for accurate misconception diagnosis)</span></label><textarea id="reasoning" value={reasoning} onChange={(e) => setReasoning(e.target.value)} readOnly={locked} rows={3} maxLength={20000} placeholder="What makes your approach work?" /><small>Brief reasoning helps AlgoAdapt quote concrete evidence instead of abstaining with insufficient_evidence.</small></div>
  </section>;
}
