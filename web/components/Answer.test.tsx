import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { Answer } from "./Answer";

const SOURCES = [
  {
    number: 1,
    document_id: "01a26224-414e-768d-ad24-f99b2f0f3857",
    title: "Despliegue de Faro",
    url: "https://github.com/xJoffre/ariadna-prueba/blob/main/docs/despliegue.md",
  },
];

test("each citation opens its source document in a new tab", () => {
  render(<Answer text="Los jueves [1] y nada más [4]." sources={SOURCES} streaming={false} />);
  const link = screen.getByRole("link", { name: "Fuente 1: Despliegue de Faro" });
  expect(link.getAttribute("href")).toBe(SOURCES[0].url);
  expect(link.getAttribute("target")).toBe("_blank");
  expect(screen.getAllByRole("link")).toHaveLength(1);
  expect(screen.getByText(/nada más \[4\]/)).toBeDefined();
});
