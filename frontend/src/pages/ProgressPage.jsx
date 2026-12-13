import { Link } from "react-router-dom";
import { api, allPages } from "../services/api";
import { Resource, StartButton, Meter } from "../components/ui";
import { flattenTree, percent } from "../lib/data";
import { useResource } from "../hooks/useResource";
async function loadProgress(signal) {
  const [progress, tree, history] = await Promise.all([
    api("/learners/me/progress", { signal }),
    api("/curriculum/tree", { signal }),
    allPages("/learners/me/history", signal),
  ]);
  const relevant = history.filter((a) => a.candidate_misconceptions.length);
  const ids = [...new Set(relevant.map((a) => a.question_id))];
  const questions = await Promise.all(
    ids.map((id) =>
      api("/questions/" + encodeURIComponent(id), { signal }).catch((e) => {
        if (e.name === "AbortError") throw e;
        return null;
      }),
    ),
  );
  return { progress, tree, history, questions: questions.filter(Boolean) };
}
export default function ProgressPage() {
  const state = useResource(loadProgress);
  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">UNDERSTANDING, OVER TIME</p>
        <h1>Progress & gaps.</h1>
        <p>Follow the evidence. Give the gaps your attention.</p>
      </div>
      <Resource state={state}>
        {({ progress, tree, history, questions }) => {
          const all = flattenTree(tree);
          return (
            <>
              <div className="grid topic-grid">
                {tree.map((t) => {
                  const rollup = progress.topics.find(
                    (x) => x.topic_id === t.topic_id,
                  );
                  const count = t.concepts.reduce(
                    (n, c) => n + c.question_count,
                    0,
                  );
                  const total = all.filter(
                    (c) => c.topic_id === t.topic_id,
                  ).length;
                  return (
                    <article
                      className="card topic-card"
                      key={t.topic_id}
                      style={{ borderTopColor: t.color_hex }}
                    >
                      <div className="section-heading">
                        <h3>{t.name}</h3>
                        <span className="badge">{count} Qs</span>
                      </div>
                      <strong className="topic-score">
                        {percent(rollup?.mastery_score)}
                      </strong>
                      <p>
                        {rollup?.concepts_assessed || 0} / {total} concepts
                        assessed
                      </p>
                      <Meter
                        value={
                          (rollup?.concepts_assessed || 0) / Math.max(1, total)
                        }
                        label={t.name + " assessed concepts"}
                      />
                      <div className="section-heading">
                        <Link to="/roadmap">Explore map ↗</Link>
                        <StartButton
                          topicId={t.topic_id}
                          disabled={!count}
                          secondary
                        />
                      </div>
                      {!count && (
                        <small>Queued for upcoming daily data batch</small>
                      )}
                    </article>
                  );
                })}
              </div>
              <section className="card">
                <div className="section-heading">
                  <h2>Recurring candidate misconceptions</h2>
                  <span className="badge">Evidence, not labels</span>
                </div>
                <p>
                  A candidate is a pattern to investigate, not a confirmed
                  misconception.
                </p>
                {progress.recurring_candidate_misconceptions.length ? (
                  progress.recurring_candidate_misconceptions.map((m) => {
                    const attempts = history.filter((a) =>
                      a.candidate_misconceptions.some(
                        (c) => c.misconception_id === m.misconception_id,
                      ),
                    );
                    const conceptIds = [
                      ...new Set(
                        attempts
                          .map(
                            (a) =>
                              questions.find(
                                (q) => q.question_id === a.question_id,
                              )?.concept_id,
                          )
                          .filter(Boolean),
                      ),
                    ];
                    return (
                      <article
                        className="misconception"
                        key={m.misconception_id}
                      >
                        <h3>
                          <code>{m.misconception_id}</code>
                          <span className="badge warn">
                            {m.count} occurrences
                          </span>
                        </h3>
                        {m.evidence.slice(0, 2).map((e, i) => (
                          <blockquote key={i}>{e}</blockquote>
                        ))}
                        {conceptIds.map((id) => (
                          <div className="section-heading" key={id}>
                            <Link to={`/roadmap?concept=${id}`}>
                              {all.find((c) => c.concept_id === id)?.name || id}{" "}
                              ↗
                            </Link>
                            <StartButton conceptId={id} secondary>
                              Remediate Concept
                            </StartButton>
                          </div>
                        ))}
                        {!conceptIds.length && (
                          <p>
                            Concept association unavailable for these recorded
                            questions.
                          </p>
                        )}
                      </article>
                    );
                  })
                ) : (
                  <div className="empty">
                    No recurring candidates yet. Keep practicing and let the
                    evidence build.
                  </div>
                )}
              </section>
            </>
          );
        }}
      </Resource>
    </>
  );
}
