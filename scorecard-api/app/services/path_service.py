"""Path validation services — DAG validation, financial constraints, step ordering."""

from collections import defaultdict, deque


def validate_step_dependencies(steps: list[dict]) -> tuple[bool, str]:
    """Validate that step dependencies form a valid DAG using Kahn's algorithm.

    Args:
        steps: List of step dicts, each with 'step_order' and 'depends_on'
               (list of step_order integers).

    Returns:
        (is_valid, error_message) — error_message is empty string when valid.
    """
    step_orders = {s["step_order"] for s in steps}

    # Build adjacency list and in-degree count
    in_degree: dict[int, int] = defaultdict(int)
    adjacency: dict[int, list[int]] = defaultdict(list)

    for order in step_orders:
        in_degree[order] = 0

    for s in steps:
        deps = s.get("depends_on") or []
        for dep in deps:
            if dep == s["step_order"]:
                return False, f"Step {s['step_order']} depends on itself"
            if dep not in step_orders:
                return False, f"Step {s['step_order']} depends on unknown step {dep}"
            adjacency[dep].append(s["step_order"])
            in_degree[s["step_order"]] += 1

    # Kahn's algorithm — topological sort
    queue: deque[int] = deque()
    for order in step_orders:
        if in_degree[order] == 0:
            queue.append(order)

    visited = 0
    while queue:
        node = queue.popleft()
        visited += 1
        for neighbor in adjacency[node]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                queue.append(neighbor)

    if visited != len(step_orders):
        return False, "Cycle detected in step dependencies"

    return True, ""


def validate_financial_constraints(steps: list[dict], constraints: dict) -> tuple[bool, str]:
    """Validate that no step suggests spending more than available cash.

    Args:
        steps: List of step dicts with 'action_params'.
        constraints: Financial constraints dict with 'available_cash'.

    Returns:
        (is_valid, error_message) — error_message is empty string when valid.
    """
    available_cash = constraints.get("available_cash", 0)

    for s in steps:
        params = s.get("action_params") or {}
        amount = params.get("amount", 0)
        if amount > available_cash:
            return False, (
                f"Step {s.get('step_order', '?')} requires ${amount:.2f} "
                f"but available cash is ${available_cash:.2f}"
            )

    return True, ""


def validate_step_order(steps: list[dict]) -> tuple[bool, str]:
    """Verify step_order values are contiguous starting from 1.

    Args:
        steps: List of step dicts with 'step_order'.

    Returns:
        (is_valid, error_message) — error_message is empty string when valid.
    """
    if not steps:
        return True, ""

    orders = sorted(s["step_order"] for s in steps)

    if orders[0] != 1:
        return False, f"Step order must start at 1, got {orders[0]}"

    for i, order in enumerate(orders):
        expected = i + 1
        if order != expected:
            if order == orders[i - 1]:
                return False, f"Duplicate step_order {order}"
            return False, f"Gap in step_order: expected {expected}, got {order}"

    return True, ""
