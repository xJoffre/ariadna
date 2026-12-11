import Image from "next/image";
import { ExternalLink, Files, X } from "lucide-react";
import { useTranslation } from "react-i18next";

import type { Source } from "@/api/model";

import styles from "./SourcesPanel.module.css";

export function SourcesPanel({
  sources,
  cited,
  onClose,
}: {
  sources: Source[];
  cited: ReadonlySet<number>;
  onClose: () => void;
}) {
  const { t } = useTranslation("chat");
  return (
    <section className={styles.panel} aria-label={t("sources.title")}>
      <div className={styles.tab}>
        <span className={styles.name}>
          <Files size={14} aria-hidden />
          {t("sources.title")}
          {sources.length > 0 && <span className={styles.count}>{sources.length}</span>}
        </span>
        <button className={styles.close} onClick={onClose} aria-label={t("sources.hide")}>
          <X size={18} aria-hidden />
        </button>
      </div>
      {sources.length === 0 ? (
        <div className={styles.empty}>
          <Image src="/illustrations/parcel.svg" width={160} height={120} alt="" unoptimized />
          <h2>{t("sources.empty.title")}</h2>
          <p>{t("sources.empty.description")}</p>
        </div>
      ) : (
        <ol className={styles.list}>
          {sources.map((source) => (
            <li key={source.document_id}>
              <a
                className={cited.has(source.number) ? styles.card : `${styles.card} ${styles.consulted}`}
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
              >
                <span className={styles.number}>{source.number}</span>
                <span>
                  <span className={styles.title}>{source.title}</span>
                  <span className={styles.where}>{new URL(source.url).pathname.slice(1)}</span>
                  <span className={styles.open}>
                    {cited.has(source.number) ? (
                      <>
                        <ExternalLink size={12} aria-hidden />
                        {t("sources.open")}
                      </>
                    ) : (
                      t("sources.consulted")
                    )}
                  </span>
                </span>
              </a>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
