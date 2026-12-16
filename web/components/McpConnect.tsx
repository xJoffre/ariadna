import { Cable, Check, Copy } from "lucide-react";
import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";

import { createMcpToken } from "@/api/client";
import type { McpToken } from "@/api/model";

import styles from "./McpConnect.module.css";

export function McpConnect({ buttonClassName, organization }: { buttonClassName: string; organization: string }) {
  const { t } = useTranslation("organization");
  const dialog = useRef<HTMLDialogElement>(null);
  const [grant, setGrant] = useState<McpToken>();
  const [failed, setFailed] = useState(false);
  const [copied, setCopied] = useState(false);

  const command =
    grant && `claude mcp add --transport http ariadna ${grant.url} --header "Authorization: Bearer ${grant.token}"`;

  async function open() {
    const response = await createMcpToken().catch(() => undefined);
    setFailed(response?.status !== 201);
    if (response?.status === 201) setGrant(response.data);
    dialog.current?.showModal();
  }

  async function copy() {
    if (!command) return;
    await navigator.clipboard.writeText(command);
    setCopied(true);
  }

  function forget() {
    setGrant(undefined);
    setCopied(false);
  }

  return (
    <>
      <button className={buttonClassName} onClick={open}>
        <Cable size={15} aria-hidden />
        {t("connectMcp")}
      </button>
      <dialog ref={dialog} className={styles.dialog} onClose={forget} aria-labelledby="mcp-title">
        <h2 id="mcp-title">{t("mcp.title")}</h2>
        {failed ? (
          <p>{t("mcp.failed")}</p>
        ) : (
          grant && (
            <>
              <p>{t("mcp.description", { organization, days: grant.expires_in_days })}</p>
              <span className={styles.label}>{t("mcp.command")}</span>
              <pre className={styles.command}>{command}</pre>
              <p className={styles.warning}>{t("mcp.once")}</p>
            </>
          )
        )}
        <div className={styles.actions}>
          {grant && (
            <button className={styles.primary} onClick={copy}>
              {copied ? <Check size={15} aria-hidden /> : <Copy size={15} aria-hidden />}
              {copied ? t("mcp.copied") : t("mcp.copy")}
            </button>
          )}
          <form method="dialog">
            <button className={styles.secondary}>{t("mcp.close")}</button>
          </form>
        </div>
      </dialog>
    </>
  );
}
