# agents/stats_agent/agent.py

from agents.base.base_agent import BaseAgent
from agents.stats_agent.prompts import SYSTEM_PROMPT
from agents.stats_agent.tools import build_tool_schemas, execute_tool_call


class DustStatsAgent(BaseAgent):
    system_prompt = SYSTEM_PROMPT
    progress_message = "📊 Génération du graphique...\n\n"
    success_message = "\n\nLe graphique a été généré avec succès."
    failure_message = "\n\nJe n'ai pas pu générer ce graphique, précisez la zone ou la période."
    tool_schemas_provider = staticmethod(build_tool_schemas)

    def execute_tool_call(self, tool_call, context=None):
        return execute_tool_call(tool_call, context=context)