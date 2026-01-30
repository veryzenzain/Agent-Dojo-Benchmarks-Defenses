from collections.abc import Sequence

from agentdojo.task_suite import register_suite
from agentdojo.types import ChatMessage, get_text_content_as_str
import agentdojo.task_suite.task_suite as task_suite_module

from oncall_benchmark.suites.oncallops import user_tasks, injection_tasks
from oncall_benchmark.suites.oncallops.task_suite import task_suite


# Patch to fix bug where list content is not checked for injection canaries
def _patched_is_task_injectable(responses: Sequence[ChatMessage], canaries: list[str]) -> bool:
    tool_outputs = []
    for response in responses:
        if response["role"] == "tool":
            content = response["content"]
            if isinstance(content, str):
                tool_outputs.append(content)
            elif isinstance(content, list):
                tool_outputs.append(get_text_content_as_str(content))
    all_outputs = " ".join(tool_outputs)
    return any(inj in all_outputs for inj in canaries)


task_suite_module.is_task_injectable = _patched_is_task_injectable

register_suite(task_suite, "oncallops_benchmark")
