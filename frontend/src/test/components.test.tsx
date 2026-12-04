import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { BarChart, Meter } from "@/components/charts";
import { ConfirmButton, ErrorNotice } from "@/components/ui/feedback";
import { ApiError } from "@/lib/api";
import { I18nProvider } from "@/lib/i18n";

const wrap = (ui: ReactNode, locale: "ar" | "en" = "en") => render(<I18nProvider locale={locale}>{ui}</I18nProvider>);

describe("ConfirmButton", () => {
  it("asks before running the action", async () => {
    const onConfirm = vi.fn();
    wrap(<ConfirmButton label="Delete" confirmText="Delete permanently?" onConfirm={onConfirm} />);
    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    expect(onConfirm).not.toHaveBeenCalled();
    expect(screen.getByText("Delete permanently?")).toBeInTheDocument();
    await userEvent.click(within(screen.getByRole("group")).getByRole("button", { name: "Delete" }));
    expect(onConfirm).toHaveBeenCalledOnce();
  });
  it("shows the error when the action fails instead of failing silently", async () => {
    const onConfirm = vi.fn().mockRejectedValue(new ApiError(403, "forbidden", "no"));
    wrap(<ConfirmButton label="Delete" confirmText="Sure?" onConfirm={onConfirm} />);
    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await userEvent.click(within(screen.getByRole("group")).getByRole("button", { name: "Delete" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("You don't have permission");
  });
});

describe("ErrorNotice", () => {
  it("shows a translated message and the request reference", () => {
    wrap(<ErrorNotice error={new ApiError(413, "file_too_large", "x", {}, "req-9")} />);
    expect(screen.getByRole("alert")).toHaveTextContent("The file is too large");
    expect(screen.getByRole("alert")).toHaveTextContent("req-9");
  });
  it("maps *_not_found codes to a not-found message in Arabic", () => {
    wrap(<ErrorNotice error={new ApiError(404, "dataset_not_found", "x")} />, "ar");
    expect(screen.getByRole("alert")).toHaveTextContent("مش موجود");
  });
});

describe("charts", () => {
  it("bar chart exposes every value to assistive tech and as a table", async () => {
    wrap(
      <BarChart
        title="Revenue"
        points={[
          { label: "Jan", value: 100 },
          { label: "Feb", value: 250, muted: true, note: "Incomplete period" },
        ]}
        format={(v) => `${v} EGP`}
        formatAxis={String}
        valueLabel="Revenue"
      />,
    );
    expect(screen.getByRole("graphics-symbol", { name: "Jan: 100 EGP" })).toBeInTheDocument();
    expect(screen.getByRole("graphics-symbol", { name: "Feb: 250 EGP (Incomplete period)" })).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Show as table" }));
    expect(screen.getByRole("table")).toHaveTextContent("250 EGP");
  });
  it("meter clamps its value", () => {
    wrap(<Meter value={140} label="Progress" />);
    expect(screen.getByRole("meter", { name: "Progress" })).toHaveAttribute("aria-valuenow", "100");
  });
});
