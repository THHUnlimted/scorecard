import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { ActionParamsForm } from "../action-params-form";

const onChange = vi.fn();

describe("ActionParamsForm", () => {
  it("renders payment amount field for pay_down_balance", () => {
    render(
      <ActionParamsForm actionType="pay_down_balance" params={{}} onChange={onChange} />
    );
    expect(screen.getByLabelText(/payment amount/i)).toBeInTheDocument();
  });

  it("renders account type and credit limit fields for open_account", () => {
    render(
      <ActionParamsForm actionType="open_account" params={{}} onChange={onChange} />
    );
    expect(screen.getByLabelText(/new account type/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/credit limit/i)).toBeInTheDocument();
  });

  it("renders text for close_account", () => {
    render(
      <ActionParamsForm actionType="close_account" params={{}} onChange={onChange} />
    );
    expect(screen.getByText(/select accounts below/i)).toBeInTheDocument();
  });

  it("renders item description for dispute_item", () => {
    render(
      <ActionParamsForm actionType="dispute_item" params={{}} onChange={onChange} />
    );
    expect(screen.getByLabelText(/item to dispute/i)).toBeInTheDocument();
  });

  it("renders credit limit for become_authorized_user", () => {
    render(
      <ActionParamsForm actionType="become_authorized_user" params={{}} onChange={onChange} />
    );
    expect(screen.getByLabelText(/account credit limit/i)).toBeInTheDocument();
  });

  it("renders new limit for request_credit_limit_increase", () => {
    render(
      <ActionParamsForm actionType="request_credit_limit_increase" params={{}} onChange={onChange} />
    );
    expect(screen.getByLabelText(/requested new credit limit/i)).toBeInTheDocument();
  });

  it("returns null for unknown action type", () => {
    const { container } = render(
      <ActionParamsForm actionType="unknown_action" params={{}} onChange={onChange} />
    );
    expect(container.firstChild).toBeNull();
  });
});
