import Image from "next/image";
import { LogIn } from "lucide-react";
import { useTranslation } from "react-i18next";

import { getLoginUrl } from "@/api/client";
import { API_URL } from "@/lib/config";

import styles from "./SignIn.module.css";

export function SignIn() {
  const { t } = useTranslation("auth");
  return (
    <main className={styles.screen}>
      <Image src="/illustrations/maze.svg" width={200} height={140} alt="" unoptimized />
      <h1 className={styles.title}>{t("title")}</h1>
      <p className={styles.description}>{t("description")}</p>
      <a className={styles.primary} href={`${API_URL}${getLoginUrl()}`}>
        <LogIn size={18} aria-hidden />
        {t("signIn")}
      </a>
    </main>
  );
}
