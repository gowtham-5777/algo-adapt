export const pretty = (value) => String(value || "").replaceAll("_", " ");
export const percent = (value) =>
  value == null ? "—" : `${Math.round(value * 100)}%`;
export const pathText = (value) =>
  Array.isArray(value) ? value.join(" › ") : value || "";
export const types = {
  coding: "Coding",
  bug_identification: "Bug Fix",
  code_tracing: "Code Trace",
  mcq: "MCQ",
  short_answer: "Short Answer",
};
export function flattenTree(topics) {
  const result = [];
  function walk(nodes, path, topic) {
    for (const node of nodes || []) {
      const entry = { ...node, path: [...path, node.name], topic };
      result.push(entry);
      walk(node.concepts, entry.path, topic);
    }
  }
  for (const topic of topics || []) walk(topic.concepts, [topic.name], topic);
  return result;
}
