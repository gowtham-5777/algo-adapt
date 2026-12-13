export const pretty = (value) => String(value || "").replaceAll("_", " ");
export const percent = (value) =>
  value == null ? "—" : `${Math.round(value * 100)}%`;
export const pathText = (value) =>
  Array.isArray(value) ? value.join(" › ") : value || "";
export const types = {
  coding: "Coding",
  bug_identification: "Bug Fix",
  code_tracing: "Code Tracing",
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

export const languageLabels = { python: "Python", java: "Java", cpp: "C++" };
export const languageLabel = value => languageLabels[value] || "Not specified";
export const statusLabel = value => pretty(value).replace(/\b\w/g, c => c.toUpperCase());
const reasonLabels = {
REMEDIATE_MISCONCEPTION: "Review Concept Gap", CLARIFY_REASONING: "Clarify Reasoning",
REVISIT_PREREQUISITE: "Review Prerequisite", PRACTICE_CONCEPT: "Continue Practice",
TRANSFER_PRACTICE: "Apply to New Pattern", INCREASE_DIFFICULTY: "Level Up Difficulty",
CHALLENGE_REVIEW: "Challenge Review", CONTROL_FIXED_NEXT: "Standard Sequence"
};
export const reasonLabel = value => reasonLabels[value] || "Continue Practice";
