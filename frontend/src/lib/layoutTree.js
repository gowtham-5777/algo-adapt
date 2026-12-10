export function layoutTree(topics, search = "") {
  const nodes = [],
    edges = [];
  let cursor = 0;
  const needle = search.toLowerCase();
  function matches(node) {
    return (
      node.name.toLowerCase().includes(needle) ||
      (node.concepts || []).some(matches)
    );
  }
  function walk(node, parent, depth, color, topicId) {
    const children = (node.concepts || []).filter(matches);
    const id = node.concept_id || `topic-${topicId}`;
    const start = cursor;
    const ys = children.map((child) =>
      walk(child, id, depth + 1, color, topicId),
    );
    const y = ys.length ? (ys[0] + ys.at(-1)) / 2 : cursor++ * 112;
    nodes.push({
      id,
      type: "concept",
      position: { x: depth * 310, y },
      data: {
        ...node,
        color,
        status: node.mastery_status || "not_assessed",
        question_count:
          node.question_count ??
          (node.concepts || []).reduce((n, c) => n + c.question_count, 0),
      },
    });
    if (parent)
      edges.push({
        id: parent + "-" + id,
        source: parent,
        target: id,
        type: "default",
        style: { stroke: color, strokeWidth: 1.5 },
      });
    if (cursor === start) cursor++;
    return y;
  }
  topics.forEach((topic) => {
    if (!needle || matches(topic)) {
      walk(topic, null, 0, topic.color_hex, topic.topic_id);
      cursor += 1;
    }
  });
  return { nodes, edges };
}
