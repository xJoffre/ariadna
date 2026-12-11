import { useState } from "react";
import { useTranslation } from "react-i18next";

import { createOrganization, selectOrganization } from "@/api/client";

import styles from "./CreateOrganization.module.css";

export function CreateOrganization({ onCreated }: { onCreated: () => void }) {
  const { t } = useTranslation("organization");
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit() {
    setBusy(true);
    const created = await createOrganization({ name: name.trim() });
    if (created.status === 201) await selectOrganization(created.data);
    onCreated();
  }

  return (
    <main className={styles.screen}>
      <form className={styles.card} action={submit}>
        <h1 className={styles.title}>{t("create.title")}</h1>
        <p className={styles.description}>{t("create.description")}</p>
        <label className={styles.field}>
          <span>{t("create.name")}</span>
          <input value={name} onChange={(event) => setName(event.target.value)} required maxLength={200} />
        </label>
        <button className={styles.primary} disabled={busy || !name.trim()}>
          {t("create.submit")}
        </button>
      </form>
    </main>
  );
}
