import { useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  Handle,
  Position,
  Panel,
  useReactFlow,
} from "@xyflow/react";
import { Network, List, Search } from "lucide-react";
import { api } from "../services/api";
import { useTheme } from "../context/contexts";
import { Resource, Drawer, StartButton, Meter } from "../components/ui";
import { flattenTree, statusLabel, percent } from "../lib/data";
import { useResource } from "../hooks/useResource";
const statuses = [
  "not_assessed",
  "needs_support",
  "developing",
  "proficient",
  "mastery_candidate",
  "mastered",
];
function ConceptNode({ data }) {
  return (
    <div className="map-node" style={{ borderLeftColor: data.color }}>
      <Handle type="target" position={Position.Left} />
      <strong>{data.name}</strong>
      <div>
        <span className="badge">{data.question_count} Qs</span>
        <span
          className={`mastery-dot status-${data.status}`}
          title={statusLabel(data.status)}
        />
        <small>{statusLabel(data.status)}</small>
      </div>
      <Handle type="source" position={Position.Right} />
    </div>
  );
}
const nodeTypes = { concept: ConceptNode };
function FitButton() {
  const { fitView } = useReactFlow();
  return (
    <Panel position="top-right">
      <button onClick={() => fitView({ padding: 0.18, duration: 300 })}>
        Fit view
      </button>
    </Panel>
  );
}
import { layoutTree } from "../lib/layoutTree";
function MapView({ topics, search, onSelect }) {
  const { theme } = useTheme();
  const graph = useMemo(() => layoutTree(topics, search), [topics, search]);
  return (
    <div className="map-canvas">
      {graph.nodes.length ? (
        <ReactFlow
          key={topics.map((t) => t.topic_id).join(",") + search}
          nodes={graph.nodes}
          edges={graph.edges}
          nodeTypes={nodeTypes}
          nodesDraggable={false}
          nodesConnectable={false}
          onNodeClick={(_, n) => onSelect(n.data.concept_id || n.id)}
          fitView
          minZoom={0.04}
          maxZoom={1.5}
          forceColorMode={theme}
          proOptions={{ hideAttribution: false }}
        >
          <Background color="var(--border-strong)" gap={22} />
          <Controls showInteractive={false} />
          <MiniMap
            nodeColor={(n) => n.data.color}
            maskColor="var(--accent-primary-soft)"
            pannable
            zoomable
          />
          <FitButton />
        </ReactFlow>
      ) : (
        <div className="empty">No matching concepts. Try a broader search.</div>
      )}
    </div>
  );
}
function TreeList({ nodes, onSelect, search }) {
  return (
    <ul className="tree-list">
      {nodes.map((n) => {
        const descendants = flattenTree([{ name: "", concepts: [n] }]);
        if (
          search &&
          !descendants.some((c) =>
            c.name.toLowerCase().includes(search.toLowerCase()),
          )
        )
          return null;
        return (
          <li key={n.concept_id}>
            <button
              className="tree-item"
              onClick={() => onSelect(n.concept_id)}
            >
              <span>{n.name}</span>
              <span className="badge">{n.question_count} Qs</span>
              <small>{statusLabel(n.mastery_status || "not_assessed")}</small>
            </button>
            {n.concepts?.length > 0 && (
              <TreeList
                nodes={n.concepts}
                search={search}
                onSelect={onSelect}
              />
            )}
          </li>
        );
      })}
    </ul>
  );
}
function Roadmap({ tree, progress }) {
  const [search, setSearch] = useState(""),
    [topic, setTopic] = useState(tree[0]?.topic_id || ""),
    [view, setView] = useState(() =>
      window.matchMedia("(max-width: 700px)").matches ? "list" : "map",
    );
  const [params, setParams] = useSearchParams();
  const selected = params.get("concept");
  const all = flattenTree(tree);
  const concept = all.find((c) => c.concept_id === selected);
  const selectedTopic = tree.find((t) => `topic-${t.topic_id}` === selected);
  const inspected = concept || selectedTopic;
  const mastery = progress.concepts.find((m) => m.concept_id === selected);
  const focused = topic ? tree.filter((t) => t.topic_id === topic) : tree;
  function select(id) {
    setParams(id ? { concept: id } : {});
  }
  return (
    <>
      <div className="card map-toolbar">
        <div className="filter-row">
          <label className="search-box">
            <Search size={17} />
            <input
              aria-label="Search concepts"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Find a concept or pattern…"
            />
          </label>
          <div className="segmented">
            <button
              aria-pressed={view === "map"}
              onClick={() => setView("map")}
            >
              <Network size={16} />
              Mind map
            </button>
            <button
              aria-pressed={view === "list"}
              onClick={() => setView("list")}
            >
              <List size={16} />
              Tree list
            </button>
          </div>
        </div>
        <div className="topic-pills">
          <button aria-pressed={!topic} onClick={() => setTopic("")}>
            All {tree.length}
          </button>
          {tree.map((t) => (
            <button
              key={t.topic_id}
              aria-pressed={topic === t.topic_id}
              onClick={() => setTopic(t.topic_id)}
            >
              {t.name}
            </button>
          ))}
        </div>
        <div className="legend">
          {statuses.map((s) => (
            <span key={s}>
              <i className={`mastery-dot status-${s}`} />
              {statusLabel(s)}
            </span>
          ))}
        </div>
      </div>
      {view === "map" ? (
        <MapView topics={focused} search={search} onSelect={select} />
      ) : (
        <div className="card">
          {focused.map((t) => (
            <section key={t.topic_id}>
              <h2
                className="topic-heading"
                style={{ borderLeftColor: t.color_hex }}
              >
                {t.name}
              </h2>
              <TreeList nodes={t.concepts} search={search} onSelect={select} />
            </section>
          ))}
        </div>
      )}
      {selected && !inspected && (
        <p className="notice">
          This concept is not in the current curriculum.{" "}
          <button onClick={() => select(null)}>Clear selection</button>
        </p>
      )}
      {inspected && (
        <Drawer title={inspected.name} onClose={() => select(null)}>
          <p className="eyebrow">CONCEPT INSPECTOR</p>
          <p>{concept ? concept.path.join(" › ") : inspected.name}</p>
          <span className="badge">
            {concept?.question_count ??
              inspected.concepts.reduce((n, c) => n + c.question_count, 0)}{" "}
            approved questions
          </span>
          {concept && (
            <>
              <h3>Evidence & mastery</h3>
              <div className="telemetry">
                {[
                  [
                    "Mastery",
                    mastery?.eligible_attempts
                      ? percent(mastery.mastery_score)
                      : "Not assessed",
                  ],
                  ["α", mastery?.alpha?.toFixed(2) || "2.00"],
                  ["β", mastery?.beta?.toFixed(2) || "2.00"],
                  ["N_eff", mastery?.effective_evidence?.toFixed(2) || "0.00"],
                  ["Eligible attempts", mastery?.eligible_attempts || 0],
                  ["Status", statusLabel(mastery?.status || "not_assessed")],
                ].map(([k, v]) => (
                  <div key={k}>
                    <small>{k}</small>
                    <strong>{v}</strong>
                  </div>
                ))}
              </div>
              <Meter
                value={mastery?.eligible_attempts ? mastery.mastery_score : 0}
              />
              <h3>Prerequisites</h3>
              {concept.prerequisite_ids_json?.length ? (
                concept.prerequisite_ids_json.map((id) => (
                  <button
                    className="text-link"
                    key={id}
                    onClick={() => select(id)}
                  >
                    {all.find((c) => c.concept_id === id)?.name || id} ↗
                  </button>
                ))
              ) : (
                <p>No prerequisites listed.</p>
              )}
            </>
          )}
          <div className="stack">
            <StartButton
              conceptId={concept?.concept_id}
              topicId={selectedTopic?.topic_id}
              disabled={
                (concept?.question_count ??
                  inspected.concepts.reduce(
                    (n, c) => n + c.question_count,
                    0,
                  )) === 0
              }
            >
              Start Adaptive Practice
            </StartButton>
            <StartButton
              conceptId={concept?.concept_id}
              topicId={selectedTopic?.topic_id}
              mode="control_static"
              secondary
              disabled={
                (concept?.question_count ??
                  inspected.concepts.reduce(
                    (n, c) => n + c.question_count,
                    0,
                  )) === 0
              }
            >
              Start Control Baseline
            </StartButton>
          </div>
          {(concept?.question_count ??
            inspected.concepts.reduce((n, c) => n + c.question_count, 0)) ===
            0 && <p className="notice">Queued for upcoming daily data batch</p>}
        </Drawer>
      )}
    </>
  );
}
export default function RoadmapPage() {
  const state = useResource((signal) =>
    Promise.all([
      api("/curriculum/tree", { signal }),
      api("/learners/me/progress", { signal }),
    ]),
  );
  return (
    <>
      <div className="page-heading">
        <p className="eyebrow">SEE THE CONNECTIONS</p>
        <h1>Your DSA mind map.</h1>
        <p>A connected curriculum. A clearer path through it.</p>
      </div>
      <Resource state={state}>
        {([tree, progress]) => <Roadmap tree={tree} progress={progress} />}
      </Resource>
    </>
  );
}
