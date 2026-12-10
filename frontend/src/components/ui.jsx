import { pretty } from "../lib/data";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Moon, Sun, X, ArrowUpRight } from "lucide-react";
import { useTheme } from "../context/contexts";
import { api } from "../services/api";
export function ThemeToggle() {
  const { theme, toggleTheme } = useTheme();
  return (
    <button
      className="theme-toggle"
      onClick={toggleTheme}
      aria-label={`Switch to ${theme === "light" ? "Roasted Espresso" : "Warm Paper"}`}
    >
      {theme === "light" ? <Sun size={16} /> : <Moon size={16} />}
      <span>{theme === "light" ? "Warm Paper" : "Roasted Espresso"}</span>
    </button>
  );
}
export function ErrorNotice({ error }) {
  return error ? (
    <div className="notice error" role="alert">
      {error.message || error}
      {error.request_id && <small>Request: {error.request_id}</small>}
    </div>
  ) : null;
}
export function Resource({ state, children }) {
  if (state.loading)
    return (
      <div className="loading" role="status">
        Loading your learning workspace…
      </div>
    );
  if (state.error)
    return (
      <>
        <ErrorNotice error={state.error} />
        <button onClick={state.retry}>Try again</button>
      </>
    );
  return children(state.data);
}
export function StartButton({
  conceptId,
  topicId,
  mode = "adaptive",
  children,
  disabled = false,
  secondary = false,
}) {
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false),
    [error, setError] = useState(null);
  async function start() {
    setBusy(true);
    setError(null);
    try {
      const body = {
        mode,
        scope_type: conceptId ? "concept" : topicId ? "topic" : "diagnostic",
        ...(conceptId
          ? { target_concept_id: conceptId }
          : topicId
            ? { target_topic_id: topicId }
            : {}),
      };
      const result = await api("/assessments", { method: "POST", body });
      navigate(`/assess/${result.assessment.assessment_id}`);
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }
  return (
    <span className="start-action">
      <button
        className={secondary ? "secondary" : "primary"}
        onClick={start}
        disabled={disabled || busy}
      >
        {busy ? "Starting…" : children || "Practice"}
        <ArrowUpRight size={15} />
      </button>
      <ErrorNotice error={error} />
    </span>
  );
}
export function Verdict({ value }) {
  const tone =
    value === "correct"
      ? "pass"
      : value === "incorrect"
        ? "fail"
        : value === "partially_correct" || value === "uncertain"
          ? "warn"
          : "";
  return (
    <span className={`badge ${tone}`}>
      {pretty(value) || "Awaiting analysis"}
    </span>
  );
}
export function Meter({ value, label }) {
  return (
    <div
      className="meter"
      role="progressbar"
      aria-label={label || "Mastery"}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round((value || 0) * 100)}
    >
      <i style={{ width: `${Math.max(0, Math.min(1, value || 0)) * 100}%` }} />
    </div>
  );
}
export function Pagination({ page, total, size = 12, onChange }) {
  const pages = Math.max(1, Math.ceil(total / size));
  return (
    <div className="pagination">
      <span>
        {total} results · Page {page} of {pages}
      </span>
      <button disabled={page <= 1} onClick={() => onChange(page - 1)}>
        Previous
      </button>
      <button disabled={page >= pages} onClick={() => onChange(page + 1)}>
        Next
      </button>
    </div>
  );
}
export function Drawer({ title, onClose, children }) {
  const ref = useRef(null);
  useEffect(() => {
    const previous = document.activeElement;
    const dialog = ref.current;
    dialog.showModal();
    return () => {
      dialog.close();
      previous?.focus();
    };
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      className="drawer"
      onCancel={onClose}
      onClick={(e) => {
        if (e.target === ref.current) onClose();
      }}
    >
      <header>
        <h2>{title}</h2>
        <button aria-label="Close inspector" onClick={onClose}>
          <X size={20} />
        </button>
      </header>
      {children}
    </dialog>
  );
}
