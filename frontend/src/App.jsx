import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route, Link } from "react-router-dom";
import { ThemeProvider } from "./context/ThemeContext";
import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import AppShell from "./components/AppShell";
import { LandingPage, AuthPage } from "./pages/PublicPages";
import "./App.css";
const Dashboard = lazy(() => import("./pages/DashboardPage"));
const Roadmap = lazy(() => import("./pages/RoadmapPage"));
const Questions = lazy(() => import("./pages/QuestionsPage"));
const Progress = lazy(() => import("./pages/ProgressPage"));
const History = lazy(() => import("./pages/HistoryPage"));
const Assessment = lazy(() => import("./pages/AssessmentStudioPage"));
export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <AuthProvider>
          <Suspense
            fallback={
              <div className="loading" role="status">
                Opening workspace…
              </div>
            }
          >
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<AuthPage key="login" />} />
              <Route
                path="/register"
                element={<AuthPage key="register" register />}
              />
              <Route element={<ProtectedRoute />}>
                <Route element={<AppShell />}>
                  <Route path="/dashboard" element={<Dashboard />} />
                  <Route path="/roadmap" element={<Roadmap />} />
                  <Route path="/questions" element={<Questions />} />
                  <Route path="/progress" element={<Progress />} />
                  <Route path="/history" element={<History />} />
                  <Route
                    path="/assess/:assessmentId"
                    element={<Assessment />}
                  />
                </Route>
              </Route>
              <Route
                path="*"
                element={
                  <main className="loading">
                    <h1>Page not found.</h1>
                    <Link className="button primary" to="/">
                      Return home
                    </Link>
                  </main>
                }
              />
            </Routes>
          </Suspense>
        </AuthProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}
