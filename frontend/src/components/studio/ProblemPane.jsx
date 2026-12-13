import { statusLabel } from "../../lib/data";
import Statement from "../Statement";
export function formatMultiline(value) {
  const text = typeof value === "string" ? value : JSON.stringify(value, null, 2);
  return text?.replace(/\\r\\n|\\n/g, "\n");
}
export function TestCases({ cases = [], unlocked = false }) {
  const visible = cases.filter((item) => unlocked || !item.is_hidden);
  return <div className="studio-tests">{visible.map((item, index) => <article className="studio-terminal" key={item.id || index}>
    <div className="studio-row"><strong>Case {index + 1}</strong><span className="studio-tag">{statusLabel(item.edge_case_tag || "example")}</span>{item.is_hidden && <span className="studio-tag">Extra Case</span>}</div>
    <small>Input</small><pre className="whitespace-pre-wrap font-mono studio-test-value">{formatMultiline(item.input_data)}</pre><small>Expected Output</small><pre className="whitespace-pre-wrap font-mono studio-test-value">{formatMultiline(item.expected_output)}</pre>
  </article>)}{!visible.length && <p>No visible test cases are provided for this question.</p>}</div>;
}
export default function ProblemPane({ question }) {
  return <div className="studio-pane-content"><p className="eyebrow">THE PROBLEM / <code>{question.question_id}</code></p><h1>{question.title}</h1><Statement text={question.statement} warm />
    <h2>Examples & boundaries</h2><TestCases cases={question.test_cases} /><div className="studio-terminal studio-boundary">AI Logic & Code Review — Evaluated for algorithmic correctness, complexity, and edge cases.</div></div>;
}
