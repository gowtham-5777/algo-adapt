import { useState } from "react";
import { Search } from "lucide-react";
import { api, allPages } from "../services/api";
import { Resource, StartButton, Pagination } from "../components/ui";
import { types, pathText } from "../lib/data";
import { useResource } from "../hooks/useResource";
export default function QuestionsPage() {
  const [search, setSearch] = useState(""),
    [topic, setTopic] = useState(""),
    [difficulty, setDifficulty] = useState(""),
    [type, setType] = useState(""),
    [page, setPage] = useState(1);
  const state = useResource((signal) =>
    Promise.all([
      allPages("/questions", signal),
      api("/curriculum/topics", { signal }),
    ]),
  );
  function change(set, value) {
    set(value);
    setPage(1);
  }
  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">PRACTICE WITH PURPOSE</p>
        <h1>The problem bank.</h1>
        <p>One concept, many ways to think. Find your next challenge.</p>
      </div>
      <Resource state={state}>
        {([questions, topics]) => {
          const filtered = questions.filter(
            (q) =>
              (!topic || q.topic_id === topic) &&
              (!difficulty || q.difficulty === difficulty) &&
              (!type || q.question_type === type) &&
              `${q.question_id} ${q.title} ${pathText(q.concept_path)}`
                .toLowerCase()
                .includes(search.toLowerCase()),
          );
          return (
            <>
              <div className="card filters">
                <div className="filter-row">
                  <label className="search-box">
                    <Search size={17} />
                    <input
                      aria-label="Search questions"
                      placeholder="Search title, ID, or concept…"
                      value={search}
                      onChange={(e) => change(setSearch, e.target.value)}
                    />
                  </label>
                  <select
                    aria-label="Filter by topic"
                    value={topic}
                    onChange={(e) => change(setTopic, e.target.value)}
                  >
                    <option value="">All topics</option>
                    {topics.map((t) => (
                      <option key={t.topic_id} value={t.topic_id}>
                        {t.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="filter-row">
                  <span className="filter-label">Difficulty</span>
                  {["", "easy", "medium", "hard"].map((d) => (
                    <button
                      key={d}
                      aria-pressed={difficulty === d}
                      onClick={() => change(setDifficulty, d)}
                    >
                      {d || "All"}
                    </button>
                  ))}
                </div>
                <div className="filter-row">
                  <span className="filter-label">Question type</span>
                  {[["", "All"], ...Object.entries(types)].map(
                    ([key, label]) => (
                      <button
                        key={key}
                        aria-pressed={type === key}
                        onClick={() => change(setType, key)}
                      >
                        {label}
                      </button>
                    ),
                  )}
                </div>
              </div>
              <div className="card table-card">
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th>ID</th>
                        <th>Question / concept</th>
                        <th>Type</th>
                        <th>Difficulty</th>
                        <th>Languages</th>
                        <th>Practice</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filtered.slice((page - 1) * 12, page * 12).map((q) => (
                        <tr key={q.question_id}>
                          <td>
                            <code>{q.question_id}</code>
                          </td>
                          <td>
                            <strong>{q.title}</strong>
                            <small>{pathText(q.concept_path)}</small>
                          </td>
                          <td>
                            <span className="badge">
                              {types[q.question_type] || q.question_type}
                            </span>
                          </td>
                          <td>
                            <span className="badge">{q.difficulty}</span>
                          </td>
                          <td className="nowrap">
                            {q.available_languages
                              .map(
                                (l) =>
                                  ({ python: "Py", java: "Java", cpp: "C++" })[
                                    l
                                  ] || l,
                              )
                              .join(" · ") || "—"}
                          </td>
                          <td>
                            <StartButton conceptId={q.concept_id} secondary />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {!filtered.length && (
                  <div className="empty">No questions match these filters.</div>
                )}
                <Pagination
                  page={page}
                  total={filtered.length}
                  onChange={setPage}
                />
              </div>
              <p className="tiny">
                Practice starts a session for the question’s concept. The
                controller selects the first question.
              </p>
            </>
          );
        }}
      </Resource>
    </>
  );
}
