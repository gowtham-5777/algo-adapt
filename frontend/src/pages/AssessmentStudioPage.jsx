import { useParams } from "react-router-dom";
import { api, allPages } from "../services/api";
import { Resource } from "../components/ui";
import { useResource } from "../hooks/useResource";
import Studio from "../components/studio/Studio";
import "../components/studio/studio.css";
export default function AssessmentStudioPage() {
  const { assessmentId } = useParams();
  const state = useResource(async (signal) => {
    const session = await api(`/assessments/${encodeURIComponent(assessmentId)}`, { signal });
    if (session.assessment.status === "awaiting_analysis") {
      const history = await allPages("/learners/me/history", signal);
      const pending = history.find((a) => a.assessment_id === assessmentId && a.status !== "complete");
      if (pending) session.pending = await api(`/attempts/${encodeURIComponent(pending.attempt_id)}`, { signal });
    }
    return session;
  }, [assessmentId]);
  return <Resource state={state}>{(data) => <Studio key={assessmentId} initial={data} />}</Resource>;
}
