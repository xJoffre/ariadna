import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { SignIn } from "./SignIn";

test("signing in starts the GitHub login on the API", () => {
  render(<SignIn onSignedIn={() => {}} />);
  expect(screen.getByRole("heading", { level: 1, name: "Encuentra lo que tu equipo ya sabe" })).toBeDefined();
  expect(screen.getByRole("link", { name: "Entrar con GitHub" }).getAttribute("href")).toBe(
    "http://api.test/auth/login",
  );
});
