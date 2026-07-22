# agents/dust_agent/agent.py

from agents.base.base_agent import BaseAgent
from agents.dust_agent.prompts import SYSTEM_PROMPT
from agents.dust_agent.tools import (
    build_tool_schemas,
    execute_tool_call,
    load_uploaded_shapefile,
    prepare_messages,
)


class DustAgent(BaseAgent):
    system_prompt = SYSTEM_PROMPT
    progress_message = "🔧 Génération de la carte...\n\n"
    success_message = "\n\nLes cartes ont été générées avec succès."
    failure_message = "\n\nJe n'ai pas pu traiter cette demande, essayez de préciser la zone avec des coordonnées géographiques."
    tool_schemas_provider = staticmethod(build_tool_schemas)
    context_loader = staticmethod(load_uploaded_shapefile)

    def build_messages(self, historique, fichier_shp_uploade):
        messages = [{"role": "system", "content": self.system_prompt}]
        messages += prepare_messages(historique, fichier_shp_uploade)
        return messages

    def execute_tool_call(self, tool_call, context=None):
        return execute_tool_call(tool_call, context=context)


def executer_agent_stream(prompt, historique, fichier_shp_uploade):
    agent = DustAgent()
    yield from agent.run(prompt, historique, fichier_shp_uploade)
