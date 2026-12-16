import {
  AlertCircle,
  Ban,
  Check,
  CircleDot,
  ExternalLink,
  LoaderCircle,
  type LucideIcon,
  MessageSquare,
  RefreshCw,
  UserRound,
} from "lucide-react";
import { useTranslation } from "react-i18next";

import type { Action } from "@/api/model";

import styles from "./ApprovalsPanel.module.css";
import type { Decision } from "./useActions";

type Shown = { kind: string; Icon: LucideIcon; where: string; title?: string; content: string };

const OUTCOME_ICONS: Record<string, LucideIcon> = { executed: Check, rejected: Ban, failed: AlertCircle };

export const ACTION_KINDS: Record<string, (args: Record<string, unknown>) => Shown> = {
  create_github_issue: (args) => ({
    kind: "issue",
    Icon: CircleDot,
    where: String(args.repository ?? ""),
    title: String(args.title ?? ""),
    content: String(args.body ?? ""),
  }),
  post_slack_message: (args) => ({
    kind: "message",
    Icon: MessageSquare,
    where: String(args.channel ?? ""),
    content: String(args.text ?? ""),
  }),
};

const RELATIVE = new Intl.RelativeTimeFormat("es", { style: "short" });

function ago(date: string, now: string) {
  const minutes = Math.round((Date.now() - Date.parse(date)) / 60000);
  if (minutes < 1) return now;
  if (minutes < 60) return RELATIVE.format(-minutes, "minute");
  if (minutes < 1440) return RELATIVE.format(-Math.round(minutes / 60), "hour");
  return RELATIVE.format(-Math.round(minutes / 1440), "day");
}

export function ApprovalsPanel({
  actions,
  failed,
  deciding,
  onDecide,
  onRetry,
}: {
  actions: Action[] | undefined;
  failed: boolean;
  deciding: ReadonlySet<string>;
  onDecide: (id: string, decision: Decision) => void;
  onRetry: () => void;
}) {
  const { t } = useTranslation("chat");
  const known = (actions ?? []).filter((action) => action.tool in ACTION_KINDS);
  const pending = known.filter((action) => action.status === "pending");
  const resolved = known.filter((action) => action.status !== "pending");

  if (failed && !actions) return <LoadFailed onRetry={onRetry} />;
  if (!actions) {
    return (
      <div className={styles.list} aria-busy="true">
        <div className={styles.skeleton} />
        <div className={`${styles.skeleton} ${styles.short}`} />
      </div>
    );
  }
  if (known.length === 0) {
    return (
      <div className={styles.empty}>
        <div className={styles.shapes} aria-hidden>
          <span className={styles.circle} />
          <span className={styles.square} />
          <span className={styles.triangle} />
        </div>
        <h2>{t("approvals.empty.title")}</h2>
        <p>{t("approvals.empty.description")}</p>
      </div>
    );
  }

  return (
    <ol className={styles.list}>
      {failed && (
        <li>
          <LoadFailed onRetry={onRetry} />
        </li>
      )}
      {pending.length > 0 && <li className={styles.section}>{t("approvals.sections.pending")}</li>}
      {pending.map((action) => (
        <li key={action.id}>
          <PendingCard action={action} busy={deciding.has(action.id)} onDecide={onDecide} />
        </li>
      ))}
      {resolved.length > 0 && <li className={styles.section}>{t("approvals.sections.resolved")}</li>}
      {resolved.map((action) => (
        <li key={action.id}>
          <ResolvedItem action={action} />
        </li>
      ))}
    </ol>
  );
}

function PendingCard({
  action,
  busy,
  onDecide,
}: {
  action: Action;
  busy: boolean;
  onDecide: (id: string, decision: Decision) => void;
}) {
  const { t } = useTranslation("chat");
  const shown = ACTION_KINDS[action.tool](action.arguments);
  return (
    <article className={`${styles.card} ${styles[shown.kind]}`}>
      <div className={styles.head}>
        <span className={styles.kind}>
          <shown.Icon size={15} aria-hidden />
        </span>
        <span className={styles.what}>
          <strong>{t(`approvals.kinds.${action.tool}`)}</strong>
          <span className={styles.where}>{shown.where}</span>
        </span>
        <time className={styles.when} dateTime={action.created_at}>
          {ago(action.created_at, t("approvals.now"))}
        </time>
      </div>
      {shown.title && <p className={styles.title}>{shown.title}</p>}
      {shown.content && <p className={styles.content}>{shown.content}</p>}
      <p className={styles.as}>
        <UserRound size={12} aria-hidden />
        {t(`approvals.as.${action.tool}`)}
      </p>
      <div className={styles.actions}>
        <button className={styles.approve} disabled={busy} onClick={() => onDecide(action.id, "approve")}>
          {busy ? <LoaderCircle size={15} aria-hidden className={styles.spin} /> : <Check size={15} aria-hidden />}
          {busy ? t("approvals.approving") : t("approvals.approve")}
        </button>
        <button className={styles.reject} disabled={busy} onClick={() => onDecide(action.id, "reject")}>
          {t("approvals.reject")}
        </button>
      </div>
    </article>
  );
}

function ResolvedItem({ action }: { action: Action }) {
  const { t } = useTranslation("chat");
  const shown = ACTION_KINDS[action.tool](action.arguments);
  const url = typeof action.result?.url === "string" ? action.result.url : undefined;
  const error = typeof action.result?.error === "string" ? action.result.error : undefined;
  const Outcome = OUTCOME_ICONS[action.status] ?? LoaderCircle;
  return (
    <div className={`${styles.done} ${styles[action.status] ?? ""}`}>
      <span className={styles.kind}>
        <shown.Icon size={15} aria-hidden />
      </span>
      <div>
        <p className={styles.title}>{shown.title || t("approvals.messageIn", { channel: shown.where })}</p>
        <span className={styles.outcome}>
          <Outcome size={12} aria-hidden />
          {t(`approvals.outcome.${action.status}`)}
          {url && (
            <a href={url} target="_blank" rel="noopener noreferrer">
              <ExternalLink size={12} aria-hidden />
              {t("approvals.openIssue")}
            </a>
          )}
        </span>
        {error && <span className={styles.detail}>{error}</span>}
      </div>
    </div>
  );
}

function LoadFailed({ onRetry }: { onRetry: () => void }) {
  const { t } = useTranslation("chat");
  return (
    <div className={styles.failedNotice} role="alert">
      <span className={`${styles.kind} ${styles.alert}`}>
        <AlertCircle size={15} aria-hidden />
      </span>
      <span>
        {t("approvals.failed.title")}
        <span className={styles.hint}>{t("approvals.failed.hint")}</span>
      </span>
      <button className={styles.retry} onClick={onRetry}>
        <RefreshCw size={14} aria-hidden />
        {t("approvals.failed.retry")}
      </button>
    </div>
  );
}
