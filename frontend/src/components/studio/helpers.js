export const languages = { python: "Python", java: "Java", cpp: "C++" };
export const isCodeQuestion = (q) => ["coding", "bug_identification"].includes(q.question_type);
export const templates = { python: "# Write your solution here.\n", java: "// Write your Java solution here.\n", cpp: "// Write your C++ solution here.\n" };
export function optionEntries(options) {
  return Array.isArray(options) ? options.map((value, i) => ({ key: String.fromCharCode(65 + i), text: typeof value === "string" ? value : JSON.stringify(value) })) : Object.entries(options || {}).map(([key, text]) => ({ key, text: typeof text === "string" ? text : JSON.stringify(text) }));
}
