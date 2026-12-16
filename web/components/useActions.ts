import { useCallback, useEffect, useState } from "react";

import { approveAction, listActions, rejectAction } from "@/api/client";
import type { Action } from "@/api/model";

const POLL_MS = 5000;

export type Decision = "approve" | "reject";

async function fetchActions(): Promise<Action[]> {
  const response = await listActions();
  if (response.status !== 200) throw new Error(`Unexpected status ${response.status} listing actions`);
  return response.data;
}

export function useActions() {
  const [actions, setActions] = useState<Action[]>();
  const [failed, setFailed] = useState(false);
  const [deciding, setDeciding] = useState<ReadonlySet<string>>(new Set());

  const refresh = useCallback(
    () =>
      fetchActions().then(
        (data) => {
          setActions(data);
          setFailed(false);
        },
        () => setFailed(true),
      ),
    [],
  );

  useEffect(() => {
    void refresh();
    const timer = setInterval(() => void refresh(), POLL_MS);
    return () => clearInterval(timer);
  }, [refresh]);

  async function decide(id: string, decision: Decision) {
    setDeciding((ids) => new Set(ids).add(id));
    try {
      await (decision === "approve" ? approveAction(id) : rejectAction(id));
    } catch {}
    await refresh();
    setDeciding((ids) => new Set([...ids].filter((item) => item !== id)));
  }

  const pending = actions?.filter((action) => action.status === "pending").length ?? 0;
  return { actions, failed, deciding, pending, refresh, decide };
}
