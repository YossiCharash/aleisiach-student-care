import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SignerSelect } from "@/components/SignerSelect";

const MANAGERS = [
  { id: "m1", full_name: "רונית" },
  { id: "m2", full_name: "אבי" },
];

describe("SignerSelect", () => {
  it("lists the managers and a none option", () => {
    render(
      <SignerSelect id="s" candidates={MANAGERS} value={null} onChange={() => {}} />
    );

    expect(screen.getByLabelText("חתום על ידי")).toHaveValue("");
    expect(screen.getByRole("option", { name: "ללא" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "רונית" })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: "אבי" })).toBeInTheDocument();
  });

  it("reports the picked manager and null for none", async () => {
    const onChange = vi.fn();
    const { rerender } = render(
      <SignerSelect id="s" candidates={MANAGERS} value={null} onChange={onChange} />
    );

    await userEvent.selectOptions(screen.getByLabelText("חתום על ידי"), "m2");
    expect(onChange).toHaveBeenLastCalledWith("m2");

    rerender(
      <SignerSelect id="s" candidates={MANAGERS} value="m2" onChange={onChange} />
    );
    await userEvent.selectOptions(screen.getByLabelText("חתום על ידי"), "");
    expect(onChange).toHaveBeenLastCalledWith(null);
  });

  it("keeps a former signer who is no longer a candidate", () => {
    render(
      <SignerSelect
        id="s"
        candidates={MANAGERS}
        value="gone"
        currentName="דנה לשעבר"
        onChange={() => {}}
      />
    );

    expect(screen.getByLabelText("חתום על ידי")).toHaveValue("gone");
    expect(screen.getByRole("option", { name: "דנה לשעבר" })).toBeInTheDocument();
  });
});
