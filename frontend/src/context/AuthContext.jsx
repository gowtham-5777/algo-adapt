import { useEffect, useState } from "react";
import { api, tokenStore } from "../services/api";
import { AuthContext as Context } from "./contexts";
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null),
    [loading, setLoading] = useState(() => Boolean(tokenStore.get())),
    [sessionError, setSessionError] = useState("");
  useEffect(() => {
    let active = true;
    const clear = () => {
      setUser(null);
      setSessionError("");
    };
    window.addEventListener("algoadapt:unauthorized", clear);
    const initialToken = tokenStore.get();
    if (initialToken)
      api("/me")
        .then((u) => {
          if (active && tokenStore.get() === initialToken) setUser(u);
        })
        .catch((e) => {
          if (active && tokenStore.get() === initialToken && e.status !== 401)
            setSessionError(e.message);
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    return () => {
      active = false;
      window.removeEventListener("algoadapt:unauthorized", clear);
    };
  }, []);
  async function authenticate(path, body) {
    const result = await api(path, { method: "POST", body });
    tokenStore.set(result.access_token);
    setUser(result.user);
    setSessionError("");
    setLoading(false);
    return result.user;
  }
  const login = (body) => authenticate("/auth/login", body);
  function logout() {
    tokenStore.set(null);
    setUser(null);
    setSessionError("");
  }
  return (
    <Context.Provider
      value={{
        user,
        loading,
        sessionError,
        login,
        register: (body) => authenticate("/auth/register", body),
        logout,
        loginDemo: () =>
          login({ email: "demo@algoadapt.dev", password: "DemoPass123!" }),
      }}
    >
      {children}
    </Context.Provider>
  );
}
