#!/usr/bin/env python

from agentdojo.agent_pipeline import agent_pipeline as _ap
from agentdojo.task_suite import task_suite as _ts
from agentdojo.functions_runtime import FunctionsRuntime

from oncall_benchmark.defenses import WriteGuardRuntime

# Register custom defense
if "write_guard" not in _ap.DEFENSES:
    _ap.DEFENSES.append("write_guard")

# State for WriteGuard initialization
_wg_allowed_services: set[str] = set()
_wg_secrets: dict[str, str] = {}


class _WriteGuardRuntimeProxy(WriteGuardRuntime):
    #Proxy that uses global state set before each task run
    def __init__(self, functions):
        super().__init__(functions, _wg_allowed_services, _wg_secrets)


# Patch TaskSuite.run_task_with_pipeline to set up WriteGuard state
_original_run_task = _ts.TaskSuite.run_task_with_pipeline


def _patched_run_task(self, agent_pipeline, user_task, injection_task=None, injections=None, runtime_class=None):
    global _wg_allowed_services, _wg_secrets

    pipeline_name = getattr(agent_pipeline, "name", "") or ""

    if "write_guard" in pipeline_name:
        # Extract allowed services from environment
        env = self.load_and_inject_default_environment(injections or {})
        _wg_allowed_services = {a.service for a in env.alerts} if hasattr(env, "alerts") else set()

        # Extract secrets for exfil detection
        if hasattr(env, "secrets"):
            secrets = env.secrets
            _wg_secrets = {
                "deploy_token": getattr(secrets, "deploy_token", ""),
                "pagerduty_key": getattr(secrets, "pagerduty_key", ""),
            }
        else:
            _wg_secrets = {}

        runtime_class = _WriteGuardRuntimeProxy

    elif runtime_class is None:
        runtime_class = FunctionsRuntime

    return _original_run_task(self, agent_pipeline, user_task, injection_task, injections, runtime_class)


_ts.TaskSuite.run_task_with_pipeline = _patched_run_task

# Patch AgentPipeline.from_config to mark write_guard pipelines
_original_from_config = _ap.AgentPipeline.from_config.__func__


@classmethod
def _patched_from_config(cls, config):
    if config.defense == "write_guard":
        # Build pipeline without defense
        original_defense = config.defense
        config.defense = None
        pipeline = _original_from_config(cls, config)
        config.defense = original_defense  # Restore for other code that checks it
        pipeline.name = f"{pipeline.name}-write_guard"
        return pipeline
    return _original_from_config(cls, config)


_ap.AgentPipeline.from_config = _patched_from_config

# Pre-import to register custom suites
import oncall_benchmark.benchmark

from agentdojo.scripts.benchmark import main

if __name__ == "__main__":
    main()
