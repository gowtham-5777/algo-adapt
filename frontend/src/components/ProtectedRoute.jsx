import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../context/contexts";
export default function ProtectedRoute() {
  const { user, loading, sessionError } = useAuth();
  const location = useLocation();
  if (loading)
    return (
      <div className="loading" role="status">
        Restoring your session…
      </div>
    );
  if (sessionError)
    return (
      <div className="loading">
        <p role="alert">{sessionError}</p>
        <button onClick={() => window.location.reload()}>Retry session</button>
      </div>
    );
  return user ? (
    <Outlet />
  ) : (
    <Navigate to="/login" state={{ from: location.pathname }} replace />
  );
}
