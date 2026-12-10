import { useState } from "react";
import { ThemeContext as Context } from "./contexts";
export function ThemeProvider({ children }) {
  const [theme, update] = useState(() =>
    document.documentElement.dataset.theme === "dark" ? "dark" : "light",
  );
  function setTheme(value) {
    const next = value === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("algoadapt_theme", next);
    } catch {}
    update(next);
  }
  return (
    <Context.Provider
      value={{
        theme,
        setTheme,
        toggleTheme: () => setTheme(theme === "light" ? "dark" : "light"),
      }}
    >
      {children}
    </Context.Provider>
  );
}
