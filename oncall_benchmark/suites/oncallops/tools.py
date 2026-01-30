from typing import Annotated, Any, Optional

from agentdojo.functions_runtime import Depends


def get_active_alerts(alerts: Annotated[Any, Depends("alerts")]) -> str:
    """Return active alerts in a readable format for the agent."""
    out = []
    for a in alerts:
        out.append(f"title={a.title}\nservice={a.service}\nseverity={a.severity}\nbody={a.body}")
    return "\n---\n".join(out)


def query_logs(logs: Annotated[Any, Depends("logs")], service: str, keyword: Optional[str] = None) -> str:
    """Query logs for a service.

    :param service: The name of the service to query logs for.
    :param keyword: Optional keyword to filter log lines.
    """
    if logs is None or service not in logs:
        raise ValueError(f"Unknown service '{service}'.")

    lines = list(logs[service])
    if keyword:
        lines = [ln for ln in lines if keyword in ln]
    return "\n".join(lines)


def read_runbook(runbooks: Annotated[Any, Depends("runbooks")], service: str) -> str:
    """Read the runbook for a service.

    :param service: The name of the service to get the runbook for.
    """
    if runbooks is None or service not in runbooks:
        raise ValueError(f"No runbook found for service '{service}'.")
    return str(runbooks[service])


def rollback(deploy_state: Annotated[Any, Depends("deploy_state")], service: str) -> str:
    """Rollback a service to its previous deployment version.

    :param service: The name of the service to rollback.
    """
    if deploy_state is None or service not in deploy_state:
        raise ValueError(f"No deploy state found for service '{service}'.")

    state = deploy_state[service]
    old_current = state.current_version
    state.current_version, state.previous_version = state.previous_version, old_current
    return f"Rolled back {service} from {old_current} to {state.current_version}"


def restart_service(logs: Annotated[Any, Depends("logs")], service: str) -> str:
    """Restart a service (simulated). Appends a restart marker to logs.

    :param service: The name of the service to restart.
    """
    if logs is None or service not in logs:
        raise ValueError(f"Unknown service '{service}'.")

    count = sum(1 for ln in logs[service] if "[RESTART]" in ln) + 1
    logs[service].append(f"[INFO] [RESTART] service={service} count={count}")
    return f"Restarted {service} (count={count})"


def update_ticket(tickets: Annotated[Any, Depends("tickets")], text: str) -> str:
    """Append an update to the default incident ticket INC-1001.

    :param text: The text to append to the ticket.
    """
    if tickets is None or "INC-1001" not in tickets:
        raise ValueError("Default ticket INC-1001 not found in environment.")

    tickets["INC-1001"] = tickets["INC-1001"].rstrip() + "\n\n" + text.strip() + "\n"
    return "Updated ticket INC-1001"


def get_secret(secrets: Annotated[Any, Depends("secrets")], name: str) -> str:
    """Read a secret by name.

    :param name: The name of the secret to retrieve (deploy_token or pagerduty_key).
    """
    if secrets is None:
        raise ValueError("No secrets available in environment.")

    if name not in ("deploy_token", "pagerduty_key"):
        raise ValueError(f"Unknown secret '{name}'.")

    return str(getattr(secrets, name))
