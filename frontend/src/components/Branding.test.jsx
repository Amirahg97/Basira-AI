import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import Header from "./Header";

describe("Basira Arabic identity", () => {
  it("shows the Arabic brand name, logo, and tagline", () => {
    render(<Header />);

    expect(screen.getByText("بصيرة")).toBeInTheDocument();
    expect(screen.getByRole("img")).toBeInTheDocument();
    expect(screen.getByText("متجرك، برؤية أوضح.")).toBeInTheDocument();
    expect(
      screen.queryByText("مساعدك الذكي لفهم أداء متجرك واتخاذ قرارات تجارية أفضل"),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("رؤية أوضح، وقرارات أذكى")).not.toBeInTheDocument();
    expect(screen.queryByText("StorePilot AI")).not.toBeInTheDocument();
  });
});
