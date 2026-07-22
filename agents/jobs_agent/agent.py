# agents/jobs_agent/agent.py

from agents.base.base_agent import BaseAgent
from agents.jobs_agent.prompts import SYSTEM_PROMPT
from agents.jobs_agent.tools import build_tool_schemas, execute_tool_call


class DustJobsAgent(BaseAgent):
    system_prompt = SYSTEM_PROMPT
    progress_message = "⏳ Lancement du calcul...\n\n"
    success_message = "\n\nLe calcul a été traité."
    failure_message = "\n\nLe calcul n'a pas pu être lancé, précisez la zone ou la période."
    tool_schemas_provider = staticmethod(build_tool_schemas)

    def execute_tool_call(self, tool_call, context=None):
        return execute_tool_call(tool_call, context=context)