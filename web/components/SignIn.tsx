import Image from "next/image";
import { LogIn, UserRound } from "lucide-react";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { demoPersonas, getLoginUrl, signInAsPersona } from "@/api/client";
import type { DemoPersona } from "@/api/model";
import { API_URL } from "@/lib/config";

import styles from "./SignIn.module.css";

export function SignIn({ onSignedIn }: { onSignedIn: () => void }) {
  const { t } = useTranslation("auth");
  const [personas, setPersonas] = useState<DemoPersona[]>([]);

  useEffect(() => {
    demoPersonas()
      .then((response) => response.status === 200 && setPersonas(response.data))
      .catch(() => {});
  }, []);

  async function enter(index: number) {
    await signInAsPersona(index);
    onSignedIn();
  }

  return (
    <main className={styles.screen}>
      <Image src="/illustrations/maze.svg" width={200} height={140} alt="" unoptimized />
      <h1 className={styles.title}>{t("title")}</h1>
      <p className={styles.description}>{t("description")}</p>
      {personas.length > 0 ? (
        <div className={styles.personas}>
          <p className={styles.hint}>{t("demo.hint")}</p>
          {personas.map((persona) => (
            <button key={persona.index} className={styles.primary} onClick={() => enter(persona.index)}>
              <UserRound size={18} aria-hidden />
              {t("demo.enterAs", { name: persona.name })}
            </button>
          ))}
        </div>
      ) : (
        <a className={styles.primary} href={`${API_URL}${getLoginUrl()}`}>
          <LogIn size={18} aria-hidden />
          {t("signIn")}
        </a>
      )}
    </main>
  );
}
