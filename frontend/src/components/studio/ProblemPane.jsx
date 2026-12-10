import Statement from "../Statement";
const display = (value) => typeof value === "string" ? value : JSON.stringify(value, null, 2);
export function TestCases({ cases = [], unlocked = false }) {
  const visible = cases.filter((item) => unlocked || !item.is_hidden);
  return <div className="studio-tests">{visible.map((item, index) => <article className="studio-terminal" key={item.id || index}>
    <div className="studio-row"><strong>Case {index + 1}</strong><span className="studio-tag">{item.edge_case_tag || "example"}</span>{item.is_hidden && <span className="studio-tag">Hidden · unlocked</span>}</div>
    <small>Input</small><pre>{display(item.input_data)}</pre><small>Expected Output</small><pre>{display(item.expected_output)}</pre>
  </article>)}{!visible.length && <p>No visible test cases are provided for this question.</p>}</div>;
}
export default function ProblemPane({ question }) {
  return <div className="studio-pane-content"><p className="eyebrow">THE PROBLEM / <code>{question.question_id}</code></p><h1>{question.title}</h1><Statement text={question.statement} warm />
    <h2>Examples & boundaries</h2><TestCases cases={question.test_cases} /><div className="studio-terminal studio-boundary">Static AI & Rubric Analysis · Learner code is never executed on the server (<code>execution_status: not_run</code>).</div></div>;
}
