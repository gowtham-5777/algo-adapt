import Statement from "../components/Statement";
import { Link, useParams } from "react-router-dom";
import { api } from "../services/api";
import { Resource } from "../components/ui";
import { pretty, pathText, types } from "../lib/data";
import { useResource } from "../hooks/useResource";
export default function AssessmentStudioPage() {
  const { assessmentId } = useParams();
  const state = useResource(
    (signal) =>
      api("/assessments/" + encodeURIComponent(assessmentId), { signal }),
    [assessmentId],
  );
  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">FOCUS. REASON. UNDERSTAND.</p>
        <h1>Assessment studio.</h1>
        <p>Your next question is ready.</p>
      </div>
      <Resource state={state}>
        {({ assessment, current_question: q, attempt_count, decision }) => (
          <>
            <div className="studio-header card">
              <span className="badge">{pretty(assessment.mode)}</span>
              <span>{pretty(assessment.scope_type)} session</span>
              <span>{attempt_count} attempts</span>
              <span className="badge">{pretty(assessment.status)}</span>
            </div>
            <div className="notice phase-notice">
              <strong>Your session is ready.</strong>
              <p>
                This Phase 3A preview loads your current question. The
                split-screen Monaco editor, answer submission, and AI diagnosis
                workspace will arrive in Phase 3B.
              </p>
            </div>
            {q ? (
              <section className="card question-statement">
                <p className="eyebrow">
                  {q.question_id} / {pathText(q.concept_path)}
                </p>
                <h2>{q.title}</h2>
                <div className="actions">
                  <span className="badge">
                    {types[q.question_type] || q.question_type}
                  </span>
                  <span className="badge">{q.difficulty}</span>
                  <span className="badge">
                    {q.available_languages.join(" · ") || "Written response"}
                  </span>
                </div>
                <Statement text={q.statement} />
                {q.options && (
                  <div className="options">
                    {(Array.isArray(q.options)
                      ? q.options
                      : Object.entries(q.options).map(([k, v]) => `${k}. ${v}`)
                    ).map((o, i) => (
                      <div className="option" key={i}>
                        {typeof o === "string" ? o : JSON.stringify(o)}
                      </div>
                    ))}
                  </div>
                )}
                {q.test_cases?.length > 0 && (
                  <>
                    <h3>Visible examples</h3>
                    {q.test_cases.map((t, i) => (
                      <div className="terminal" key={t.id || i}>
                        <small>{t.edge_case_tag || `Example ${i + 1}`}</small>
                        <pre>
                          Input:{" "}
                          {typeof t.input_data === "string"
                            ? t.input_data
                            : JSON.stringify(t.input_data, null, 2)}
                          {"\n"}Expected:{" "}
                          {typeof t.expected_output === "string"
                            ? t.expected_output
                            : JSON.stringify(t.expected_output, null, 2)}
                        </pre>
                      </div>
                    ))}
                  </>
                )}
              </section>
            ) : (
              <section className="card empty">
                This session has no current question.{" "}
                <Link to="/dashboard">Return to dashboard</Link>
              </section>
            )}
            {decision && (
              <p className="tiny">
                <code>{decision.reason_code}</code> · Policy{" "}
                {decision.policy_version}
              </p>
            )}
            <Link to="/questions">← Back to problem bank</Link>
          </>
        )}
      </Resource>
    </>
  );
}
