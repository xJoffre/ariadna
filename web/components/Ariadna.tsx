"use client";

import "@/lib/i18n";

import { useCallback, useEffect, useState } from "react";

import { me, selectOrganization } from "@/api/client";
import type { ProfileOutput } from "@/api/model";

import { ChatScreen } from "./ChatScreen";
import { CreateOrganization } from "./CreateOrganization";
import { SignIn } from "./SignIn";

type Session = { state: "loading" } | { state: "signedOut" } | { state: "ready"; profile: ProfileOutput };

async function fetchSession(): Promise<Session> {
  let response = await me();
  const first = response.status === 200 ? response.data.organizations[0] : undefined;
  if (response.status === 200 && response.data.organization_id === null && first) {
    await selectOrganization({ organization_id: first.organization_id });
    response = await me();
  }
  if (response.status === 401) return { state: "signedOut" };
  if (response.status !== 200) throw new Error(`Unexpected status ${response.status} loading the session`);
  return { state: "ready", profile: response.data };
}

export function Ariadna() {
  const [session, setSession] = useState<Session>({ state: "loading" });
  const reload = useCallback(() => void fetchSession().then(setSession), []);

  useEffect(() => {
    fetchSession().then(setSession);
  }, []);

  if (session.state === "loading") return null;
  if (session.state === "signedOut") return <SignIn onSignedIn={reload} />;
  if (session.profile.organizations.length === 0) return <CreateOrganization onCreated={reload} />;
  return <ChatScreen key={session.profile.organization_id} profile={session.profile} onChanged={reload} />;
}
