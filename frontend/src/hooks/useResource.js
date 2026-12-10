import { useEffect, useEffectEvent, useState } from "react";
export function useResource(loader, deps = []) {
  const key = JSON.stringify(deps);
  const [revision, reload] = useState(0);
  const [state, setState] = useState({
    data: null,
    error: null,
    loading: true,
    key: null,
    revision: -1,
  });
  const load = useEffectEvent((signal) => loader(signal));
  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted)
          setState({ data, error: null, loading: false, key, revision });
      })
      .catch((error) => {
        if (!controller.signal.aborted)
          setState({ data: null, error, loading: false, key, revision });
      });
    return () => controller.abort();
  }, [key, revision]);
  return {
    ...state,
    loading: state.key !== key || state.revision !== revision,
    retry: () => reload((x) => x + 1),
  };
}
