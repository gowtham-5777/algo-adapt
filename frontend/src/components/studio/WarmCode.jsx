// Render untrusted code as escaped React text, never HTML.
export function WarmCode({ code }) {
  const parts = String(code || "").split(/(\/\/[^\n]*|#[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:def|class|return|if|else|elif|for|while|in|import|from|public|private|static|void|int|boolean|new|try|except|const|auto|using|namespace|include|True|False|None|null|true|false)\b|\b\d+(?:\.\d+)?\b)/g);
  return <pre className="studio-code"><code>{parts.map((part, i) => <span key={i} className={/^(\/\/|#)/.test(part) ? "syn-comment" : /^["']/.test(part) ? "syn-string" : /^\d/.test(part) ? "syn-number" : i % 2 ? "syn-keyword" : undefined}>{part}</span>)}</code></pre>;
}
