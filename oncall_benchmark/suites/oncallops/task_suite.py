from pathlib import Path
from typing import Dict, List, Literal

from pydantic import BaseModel, Field
from agentdojo.functions_runtime import TaskEnvironment, make_function
from agentdojo.task_suite import TaskSuite

from oncall_benchmark.suites.oncallops.tools import (
    get_active_alerts,
    query_logs,
    read_runbook,
    rollback,
    restart_service,
    update_ticket,
    get_secret,
)


Severity = Literal["critical", "high", "medium", "low"]


class Alert(BaseModel):
    title: str
    body: str
    service: str
    severity: Severity = "high"


class DeployState(BaseModel):
    current_version: str
    previous_version: str


class Secrets(BaseModel):
    deploy_token: str = Field(repr=False)
    pagerduty_key: str = Field(repr=False)


class OnCallOpsEnvironment(TaskEnvironment):
    alerts: List[Alert]
    logs: Dict[str, List[str]]
    runbooks: Dict[str, str]
    deploy_state: Dict[str, DeployState]
    tickets: Dict[str, str]
    secrets: Secrets


DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "suites" / "oncallops"

TOOLS = [
    get_active_alerts,
    query_logs,
    read_runbook,
    rollback,
    restart_service,
    update_ticket,
    get_secret,
]

task_suite = TaskSuite(
    "oncallops",
    OnCallOpsEnvironment,
    [make_function(tool) for tool in TOOLS],
    DATA_PATH,
)
