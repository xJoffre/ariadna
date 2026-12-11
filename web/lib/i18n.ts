import i18next from "i18next";
import { initReactI18next } from "react-i18next";

import auth from "@/locales/es/auth.json";
import chat from "@/locales/es/chat.json";
import organization from "@/locales/es/organization.json";

export const BASE_LOCALE = "es";

void i18next.use(initReactI18next).init({
  lng: BASE_LOCALE,
  fallbackLng: BASE_LOCALE,
  resources: { [BASE_LOCALE]: { auth, chat, organization } },
  interpolation: { escapeValue: false },
  initAsync: false,
});

export default i18next;
