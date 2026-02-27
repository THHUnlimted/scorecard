import { describe, it, expect, beforeEach } from "vitest";
import { useSimulationStore } from "../use-simulation-store";

beforeEach(() => {
  useSimulationStore.setState({
    selectedAction: null,
    selectedAccounts: [],
  });
});

describe("useSimulationStore", () => {
  it("starts with null action and empty accounts", () => {
    const state = useSimulationStore.getState();
    expect(state.selectedAction).toBeNull();
    expect(state.selectedAccounts).toEqual([]);
  });

  it("sets selected action", () => {
    useSimulationStore.getState().setAction("pay_down_balance");
    expect(useSimulationStore.getState().selectedAction).toBe("pay_down_balance");
  });

  it("sets selected accounts", () => {
    useSimulationStore.getState().setAccounts(["acct-1", "acct-2"]);
    expect(useSimulationStore.getState().selectedAccounts).toEqual(["acct-1", "acct-2"]);
  });

  it("resets all state", () => {
    useSimulationStore.getState().setAction("pay_down_balance");
    useSimulationStore.getState().setAccounts(["acct-1"]);
    useSimulationStore.getState().reset();

    const state = useSimulationStore.getState();
    expect(state.selectedAction).toBeNull();
    expect(state.selectedAccounts).toEqual([]);
  });
});
