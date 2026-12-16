import { Files, Inbox, X } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { Source } from "@/api/model";

import { ApprovalsPanel } from "./ApprovalsPanel";
import styles from "./SidePanel.module.css";
import { SourcesPanel } from "./SourcesPanel";
import type { useActions } from "./useActions";

export type Tab = "sources" | "approvals";

export function SidePanel({
  tab,
  onTab,
  sources,
  cited,
  approvals,
  onClose,
}: {
  tab: Tab;
  onTab: (tab: Tab) => void;
  sources: Source[];
  cited: ReadonlySet<number>;
  approvals: ReturnType<typeof useActions>;
  onClose: () => void;
}) {
  const { t } = useTranslation("chat");
  return (
    <section className={styles.panel}>
      <div className={styles.tabs} role="tablist">
        <button
          className={styles.tab}
          role="tab"
          id="tab-sources"
          aria-selected={tab === "sources"}
          aria-controls="panel-side"
          onClick={() => onTab("sources")}
        >
          <Files size={14} aria-hidden />
          {t("sources.title")}
          {sources.length > 0 && <span className={styles.count}>{sources.length}</span>}
        </button>
        <button
          className={styles.tab}
          role="tab"
          id="tab-approvals"
          aria-selected={tab === "approvals"}
          aria-controls="panel-side"
          onClick={() => onTab("approvals")}
        >
          <Inbox size={14} aria-hidden />
          {t("approvals.title")}
          {approvals.pending > 0 && <span className={styles.badge}>{approvals.pending}</span>}
        </button>
        <button className={styles.close} onClick={onClose} aria-label={t("panel.hide")}>
          <X size={18} aria-hidden />
        </button>
      </div>
      <div className={styles.body} role="tabpanel" id="panel-side" aria-labelledby={`tab-${tab}`}>
        {tab === "sources" ? (
          <SourcesPanel sources={sources} cited={cited} />
        ) : (
          <ApprovalsPanel
            actions={approvals.actions}
            failed={approvals.failed}
            deciding={approvals.deciding}
            onDecide={(id, decision) => void approvals.decide(id, decision)}
            onRetry={() => void approvals.refresh()}
          />
        )}
      </div>
    </section>
  );
}
