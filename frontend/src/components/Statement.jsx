import { Fragment } from "react";
import { WarmCode } from "./studio/WarmCode";

function inline(text) {
  return text
    .split(/(`[^`]+`|\*\*[^*]+\*\*)/g)
    .map((part, i) =>
      part.startsWith("`") ? (
        <code key={i}>{part.slice(1, -1)}</code>
      ) : part.startsWith("**") ? (
        <strong key={i}>{part.slice(2, -2)}</strong>
      ) : (
        <Fragment key={i}>{part}</Fragment>
      ),
    );
}

// Render the bank's prose and code fences as React text, never executable HTML.
export default function Statement({ text, warm = false }) {
  const normalized = String(text || "").replaceAll("\\n", "\n");
  return (
    <div className="statement">
      {normalized.split(/```/g).map((part, index) => {
        if (index % 2)
          return (
            warm ? <WarmCode key={index} code={part.replace(/^(python|java|cpp|c\+\+|text)?\n/, "")} /> : <pre className="code-block" key={index}>{part.replace(/^(python|java|cpp|c\+\+|text)?\n/, "")}</pre>
          );
        return (
          <div key={index}>
            {part
              .split(/\n\s*\n/)
              .filter(Boolean)
              .map((paragraph, i) =>
                /^#{1,3} /.test(paragraph) ? (
                  <h3 key={i}>{inline(paragraph.replace(/^#{1,3} /, ""))}</h3>
                ) : (
                  <p className="preserve" key={i}>
                    {inline(paragraph)}
                  </p>
                ),
              )}
          </div>
        );
      })}
    </div>
  );
}
