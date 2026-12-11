import { Fragment } from "react";
import { useTranslation } from "react-i18next";

import type { Source } from "@/api/model";
import { splitCitations } from "@/lib/citations";

import styles from "./Answer.module.css";

export function Answer({
  text,
  sources,
  streaming,
}: {
  text: string;
  sources: Source[];
  streaming: boolean;
}) {
  const { t } = useTranslation("chat");
  const byNumber = new Map(sources.map((source) => [source.number, source]));
  return (
    <p className={styles.answer} aria-busy={streaming}>
      {splitCitations(text, new Set(byNumber.keys())).map((part, index) => {
        if (part.kind === "text") return <Fragment key={index}>{part.text}</Fragment>;
        const source = byNumber.get(part.number)!;
        return (
          <a
            key={index}
            className={styles.cite}
            href={source.url}
            target="_blank"
            rel="noopener noreferrer"
            aria-label={t("sources.cite", { number: source.number, title: source.title })}
          >
            {source.number}
          </a>
        );
      })}
      {streaming && <span className={styles.caret} />}
    </p>
  );
}
