import Image from "next/image";
import { ArrowUp, ChevronUp, Inbox, Lock, LogOut, Plug, RotateCcw, Square } from "lucide-react";
import { type KeyboardEvent, useEffect, useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { getInstallGithubUrl, getInstallGoogleUrl, getInstallSlackUrl, logout, selectOrganization } from "@/api/client";
import type { ProfileOutput, Source } from "@/api/model";
import { ChatRequestError, streamChat } from "@/lib/chat-stream";
import { citedNumbers } from "@/lib/citations";
import { API_URL } from "@/lib/config";

import { Answer } from "./Answer";
import { ACTION_KINDS } from "./ApprovalsPanel";
import styles from "./ChatScreen.module.css";
import { SidePanel, type Tab } from "./SidePanel";
import { McpConnect } from "./McpConnect";
import { useActions } from "./useActions";

type Turn = {
  id: number;
  question: string;
  sources: Source[];
  answer: string;
  status: "searching" | "answering" | "done" | "failed";
  reason?: string;
  step?: { tool: string; detail: string };
  proposals?: number;
};

const MANAGER_ROLES = new Set(["owner", "admin"]);
const STEP_KEYS: Record<string, string> = {
  search_documents: "searchDocuments",
  read_document: "readDocument",
  create_github_issue: "createGithubIssue",
  post_slack_message: "postSlackMessage",
};

export function ChatScreen({ profile, onChanged }: { profile: ProfileOutput; onChanged: () => void }) {
  const { t } = useTranslation(["chat", "organization", "auth"]);
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [sheetOpen, setSheetOpen] = useState(false);
  const [tab, setTab] = useState<Tab>("sources");
  const approvals = useActions();
  const controller = useRef<AbortController | null>(null);
  const lastTurnId = useRef(0);
  const thread = useRef<HTMLOListElement>(null);

  const organization = profile.organizations.find(
    (membership) => membership.organization_id === profile.organization_id,
  )!;
  const current = turns.at(-1);
  const busy = current?.status === "searching" || current?.status === "answering";
  const sources = current?.sources ?? [];
  const cited = citedNumbers(current?.answer ?? "", new Set(sources.map((source) => source.number)));

  useEffect(() => {
    thread.current?.scrollTo({ top: thread.current.scrollHeight });
  }, [turns]);

  function update(id: number, change: (turn: Turn) => Partial<Turn>) {
    setTurns((all) => all.map((turn) => (turn.id === id ? { ...turn, ...change(turn) } : turn)));
  }

  async function ask(question: string) {
    const id = ++lastTurnId.current;
    const request = new AbortController();
    controller.current = request;
    setTurns((all) => [...all, { id, question, sources: [], answer: "", status: "searching" }]);
    setDraft("");
    try {
      await streamChat(question, request.signal, (event) => {
        if (event.type === "step") update(id, () => ({ step: { tool: event.tool, detail: event.detail } }));
        if (event.type === "step" && event.tool in ACTION_KINDS) {
          update(id, (turn) => ({ proposals: (turn.proposals ?? 0) + 1 }));
          void approvals.refresh();
        }
        if (event.type === "sources") update(id, () => ({ sources: event.sources, status: "answering" }));
        if (event.type === "token") update(id, (turn) => ({ answer: turn.answer + event.text }));
        if (event.type === "done") update(id, () => ({ status: "done" }));
        if (event.type === "error") update(id, () => ({ status: "failed", reason: event.reason }));
      });
    } catch (error) {
      const reason = error instanceof ChatRequestError && error.status === 429 ? "rateLimited" : "requestFailed";
      update(id, () => (request.signal.aborted ? { status: "done" } : { status: "failed", reason }));
    }
  }

  function send() {
    const question = draft.trim();
    if (question && !busy) void ask(question);
  }

  function submitOnEnter(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  async function switchOrganization(organizationId: string) {
    await selectOrganization({ organization_id: organizationId });
    setTurns([]);
    onChanged();
  }

  function review() {
    setTab("approvals");
    setSheetOpen(true);
  }

  async function signOut() {
    await logout();
    onChanged();
  }

  return (
    <div className={styles.app}>
      <nav className={styles.rail}>
        <Image src="/logo.svg" width={32} height={32} alt="Ariadna" unoptimized />
        <button className={styles.railButton} onClick={signOut} aria-label={t("auth:signOut")} title={t("auth:signOut")}>
          <LogOut size={18} aria-hidden />
        </button>
      </nav>

      <div className={styles.chat}>
        <header className={styles.bar}>
          <label className={styles.organization}>
            <span className={styles.visuallyHidden}>{t("organization:picker")}</span>
            <select value={organization.organization_id} onChange={(event) => switchOrganization(event.target.value)}>
              {profile.organizations.map((membership) => (
                <option key={membership.organization_id} value={membership.organization_id}>
                  {membership.name}
                </option>
              ))}
            </select>
          </label>
          {profile.demo ? (
            <span className={styles.demoBadge}>{t("organization:demoBadge")}</span>
          ) : (
            <>
              {MANAGER_ROLES.has(organization.role) && (
                <a className={styles.pill} href={`${API_URL}${getInstallGithubUrl()}`}>
                  <Plug size={15} aria-hidden />
                  {t("organization:connectGitHub")}
                </a>
              )}
              <a className={styles.pill} href={`${API_URL}${getInstallGoogleUrl()}`}>
                <Plug size={15} aria-hidden />
                {t("organization:connectDrive")}
              </a>
              <a className={styles.pill} href={`${API_URL}${getInstallSlackUrl()}`}>
                <Plug size={15} aria-hidden />
                {t("organization:connectSlack")}
              </a>
              <McpConnect buttonClassName={styles.pill} organization={organization.name} />
            </>
          )}
        </header>

        {turns.length === 0 ? (
          <div className={styles.empty}>
            <Image src="/illustrations/yarn.svg" width={210} height={120} alt="" unoptimized />
            <h1>{t("empty.title", { organization: organization.name })}</h1>
            <p>{t("empty.description")}</p>
          </div>
        ) : (
          <ol className={styles.thread} ref={thread}>
            {turns.map((turn) => (
              <li key={turn.id} className={styles.turn}>
                <span className={styles.who}>{t("turn.you")}</span>
                <p className={styles.question}>{turn.question}</p>
                <TurnAnswer turn={turn} onRetry={() => ask(turn.question)} onReview={review} />
              </li>
            ))}
          </ol>
        )}

        {(sources.length > 0 || approvals.pending > 0) && (
          <button className={styles.sheetToggle} onClick={() => setSheetOpen((open) => !open)} aria-expanded={sheetOpen}>
            {sheetOpen
              ? t("panel.hide")
              : [
                  sources.length > 0 && t("sources.show", { count: sources.length }),
                  approvals.pending > 0 && t("approvals.pending", { count: approvals.pending }),
                ]
                  .filter(Boolean)
                  .join(" · ")}
            <ChevronUp size={16} aria-hidden className={sheetOpen ? styles.flipped : undefined} />
          </button>
        )}

        <form className={styles.composer} action={send}>
          <div className={styles.box}>
            <label className={styles.visuallyHidden} htmlFor="question">
              {t("composer.label")}
            </label>
            <textarea
              id="question"
              rows={1}
              value={draft}
              placeholder={t("composer.placeholder")}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={submitOnEnter}
            />
            {busy ? (
              <button type="button" className={styles.stop} onClick={() => controller.current?.abort()} aria-label={t("composer.stop")}>
                <Square size={14} aria-hidden />
              </button>
            ) : (
              <button className={styles.send} disabled={!draft.trim()} aria-label={t("composer.send")}>
                <ArrowUp size={18} aria-hidden />
              </button>
            )}
          </div>
          <p className={styles.hint}>
            <Lock size={12} aria-hidden />
            {t("composer.permissions")}
          </p>
        </form>
      </div>

      <aside className={sheetOpen ? `${styles.sources} ${styles.sheetOpen}` : styles.sources}>
        <SidePanel
          tab={tab}
          onTab={setTab}
          sources={sources}
          cited={cited}
          approvals={approvals}
          onClose={() => setSheetOpen(false)}
        />
      </aside>
    </div>
  );
}

function TurnAnswer({ turn, onRetry, onReview }: { turn: Turn; onRetry: () => void; onReview: () => void }) {
  const { t } = useTranslation("chat");

  if (turn.status === "searching") {
    const key = turn.step && STEP_KEYS[turn.step.tool];
    const step = key && t(`turn.steps.${key}`, { detail: turn.step?.detail });
    return <p className={styles.status}>{step || t("turn.searching")}</p>;
  }

  if (turn.status === "failed") {
    return (
      <div className={styles.notice}>
        <Image src="/illustrations/knot.svg" width={84} height={50} alt="" unoptimized />
        <span>
          {turn.answer && <span className={styles.partial}>{turn.answer}</span>}
          {t(`failed.${turn.reason}`)}
          <span className={styles.noticeHint}>{t("failed.hint")}</span>
        </span>
        <button className={styles.pill} onClick={onRetry}>
          <RotateCcw size={14} aria-hidden />
          {t("failed.retry")}
        </button>
      </div>
    );
  }

  if (turn.status === "done" && !turn.answer) {
    return (
      <div className={styles.notice}>
        <Image src="/illustrations/empty-spool.svg" width={64} height={56} alt="" unoptimized />
        <span>
          {t("noAnswer.title")}
          <span className={styles.noticeHint}>{t("noAnswer.hint")}</span>
        </span>
      </div>
    );
  }

  return (
    <>
      <span className={styles.who}>{turn.status === "answering" ? t("turn.writing") : t("turn.assistant")}</span>
      <Answer text={turn.answer} sources={turn.sources} streaming={turn.status === "answering"} />
      {(turn.proposals ?? 0) > 0 && (
        <div className={`${styles.notice} ${styles.proposed}`}>
          <span className={styles.kind}>
            <Inbox size={15} aria-hidden />
          </span>
          <span>
            {t("approvals.proposed", { count: turn.proposals })}
            <span className={styles.noticeHint}>{t("approvals.proposedHint", { count: turn.proposals })}</span>
          </span>
          <button className={styles.pill} onClick={onReview}>
            {t("approvals.review")}
          </button>
        </div>
      )}
    </>
  );
}
