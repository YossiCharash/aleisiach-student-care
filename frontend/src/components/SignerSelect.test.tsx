import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { SignerSelect } from "@/components/SignerSelect";

const STAFF = [
  { id: "m1", full_name: "רונית" },
  { id: "i2", full_name: "אבי" },
];

describe("SignerSelect", () => {
  it("shows the chosen signers on the trigger", () => {
    render(<SignerSelect candidates={STAFF} value={["m1", "i2"]} onChange={() => {}} />);

    expect(screen.getByRole("button", { name: "חתום על ידי" })).toHaveTextContent(
      "רונית, אבי"
    );
  });

  it("adds and removes signers from the list", async () => {
    const onChange = vi.fn();
    const user = userEvent.setup();
    render(<SignerSelect candidates={STAFF} value={["m1"]} onChange={onChange} />);

    await user.click(screen.getByRole("button", { name: "חתום על ידי" }));
    await user.click(screen.getByRole("menuitemcheckbox", { name: "אבי" }));
    expect(onChange).toHaveBeenLastCalledWith(["m1", "i2"]);

    await user.click(screen.getByRole("menuitemcheckbox", { name: "רונית" }));
    expect(onChange).toHaveBeenLastCalledWith([]);
  });

  it("keeps a former signer who is no longer a candidate", async () => {
    const user = userEvent.setup();
    render(
      <SignerSelect
        candidates={STAFF}
        value={["gone"]}
        current={[{ id: "gone", full_name: "דנה לשעבר" }]}
        onChange={() => {}}
      />
    );

    const trigger = screen.getByRole("button", { name: "חתום על ידי" });
    expect(trigger).toHaveTextContent("דנה לשעבר");
    await user.click(trigger);
    expect(screen.getByRole("menuitemcheckbox", { name: "דנה לשעבר" })).toHaveAttribute(
      "aria-checked",
      "true"
    );
  });
});
