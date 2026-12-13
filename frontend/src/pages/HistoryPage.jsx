import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { api, allPages } from "../services/api";
import { Resource, Drawer, Pagination, Verdict } from "../components/ui";
import { pathText, types, pretty, languageLabel, reasonLabel } from "../lib/data";
import { useResource } from "../hooks/useResource";
function AttemptInspector({ id, onClose }) {
  const state = useResource(
    (signal) => api("/attempts/" + encodeURIComponent(id), { signal }),
    [id],
  );
  return (
    <Drawer title="Attempt inspection" onClose={onClose}>
      <Resource state={state}>
        {(result) => (
          <>
            <p className="eyebrow">{result.attempt.question_id}</p>
            <Verdict value={result.analysis?.correctness} />
            <h3>Submitted answer</h3>
            <pre className="code-block">
              {result.attempt.submitted_answer || "No answer submitted."}
            </pre>
            <h3>Your reasoning</h3>
            <p className="preserve">
              {result.attempt.reasoning_text || "No reasoning supplied."}
            </p>
            <h3>Attempt Summary</h3>
            <dl className="telemetry">
<div><dt>Language</dt><dd>{languageLabel(result.attempt.selected_language)}</dd></div>
<div><dt>Hints used</dt><dd>{result.attempt.hint_level}</dd></div>
<div><dt>Time spent</dt><dd>{result.attempt.elapsed_seconds == null ? "Not recorded" : Math.round(result.attempt.elapsed_seconds) + " seconds"}</dd></div>
<div><dt>Evaluation</dt><dd>AI Logic Review</dd></div></dl>
{(result.analysis?.candidate_misconceptions || result.analysis?.candidate_misconceptions_json || []).filter(c => c.label).map((c, i) => <p key={i}>{c.label}</p>)}
            <h3>AI evidence</h3>
            {result.analysis?.evidence_json?.length ? (
              result.analysis.evidence_json.map((e, i) => (
                <blockquote key={i}>
                  <code>{e.reference}</code>
                  <p>{e.observation}</p>
                  <small>{e.kind}</small>
                </blockquote>
              ))
            ) : (
              <p>
                No diagnostic evidence available. Control sessions expose
                correctness only.
              </p>
            )}
            <h3>Feedback</h3>
            <p className="preserve">
              {result.feedback_displayed ||
                result.fallback_message ||
                "No feedback yet."}
            </p>
            {result.next_decision && (
              <>
                <h3>Next Step</h3>
                <p>{reasonLabel(result.next_decision.reason_code)}</p>

              </>
            )}
          </>
        )}
      </Resource>
    </Drawer>
  );
}
async function loadHistory(signal) {
  const history = await allPages("/learners/me/history", signal);
  const ids = [...new Set(history.map((a) => a.question_id))];
  const questions = await Promise.all(
    ids.map((id) =>
      api("/questions/" + encodeURIComponent(id), { signal }).catch((e) => {
        if (e.name === "AbortError") throw e;
        return null;
      }),
    ),
  );
  return history.map((a) => ({
    ...a,
    question_type: questions.find((q) => q?.question_id === a.question_id)
      ?.question_type,
  }));
}
export default function HistoryPage() {
  const state = useResource(loadHistory);
  const [search, setSearch] = useState(""),
    [verdict, setVerdict] = useState(""),
    [page, setPage] = useState(1);
  const [params, setParams] = useSearchParams();
  const selected = params.get("attempt");
  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">A RECORD OF YOUR REASONING</p>
        <h1>Attempt history.</h1>
        <p>Every answer. Every insight. Every next step.</p>
      </div>
      <div className="card filter-row">
        <input
          aria-label="Search attempt history"
          placeholder="Search question, concept, candidate, or reason…"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
        />
        <select
          aria-label="Filter verdict"
          value={verdict}
          onChange={(e) => {
            setVerdict(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All verdicts</option>
          {[
            "correct",
            "partially_correct",
            "incorrect",
            "uncertain",
            "pending",
          ].map((v) => (
            <option key={v} value={v}>
              {pretty(v)}
            </option>
          ))}
        </select>
      </div>
      <Resource state={state}>
        {(rows) => {
          const filtered = rows.filter(
            (a) =>
              (!verdict || (a.correctness || "pending") === verdict) &&
              [
                a.question_title,
                pathText(a.concept_path),
                a.candidate_misconceptions
                  .map((c) => c.misconception_id)
                  .join(" "),
                a.reason_codes.join(" "),
              ]
                .join(" ")
                .toLowerCase()
                .includes(search.toLowerCase()),
          );
          return (
            <div className="card table-card">
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Date / Time</th>
                      <th>Question / Concept</th>
                      <th>Type</th>
                      <th>Verdict</th>

                      <th>Next Step</th>

                    </tr>
                  </thead>
                  <tbody>
                    {filtered.slice((page - 1) * 12, page * 12).map((a) => (
                      <tr
                        key={a.attempt_id}
                        className="clickable"
                        onClick={() => setParams({ attempt: a.attempt_id })}
                      >
                        <td>
                          {new Date(a.submitted_at).toLocaleDateString()}
                          <small>
                            {new Date(a.submitted_at).toLocaleTimeString()}
                          </small>
                        </td>
                        <td>
                          <button
                            className="text-link"
                            onClick={() => setParams({ attempt: a.attempt_id })}
                          >
                            {a.question_title}
                          </button>
                          <small>{pathText(a.concept_path)}</small>
                        </td>
                        <td>{types[a.question_type] || "Unavailable"}{a.selected_language &&  " · " + languageLabel(a.selected_language)}</td>
                        <td>
                          <Verdict value={a.correctness} />
                        </td>
                        <td>{a.reason_codes.map(reasonLabel).join( " · ") || "—"}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {!filtered.length && (
                <div className="empty">
                  No attempts to show. Your next practice session is a good
                  place to start.
                </div>
              )}
              <Pagination
                page={page}
                total={filtered.length}
                onChange={setPage}
              />
            </div>
          );
        }}
      </Resource>
      {selected && (
        <AttemptInspector
          key={selected}
          id={selected}
          onClose={() => setParams({})}
        />
      )}
    </>
  );
}
