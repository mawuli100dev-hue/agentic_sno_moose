# agents/supervisor/agent.py

import json

from agents.base.config import MODEL, get_client, logger
from agents.supervisor.prompts import SUPERVISOR_PROMPT
from agents.dust_agent.agent import executer_agent_stream as executer_map_agent
from agents.stats_agent.agent import DustStatsAgent
from agents.jobs_agent.agent import DustJobsAgent


TOOLS_SUPERVISOR = [
    {
        "type": "function",
        "function": {
            "name": "delegate_to_map_agent",
            "description": "Délègue à l'agent spécialisé dans la génération de cartes spatiales",
            "parameters": {
                "type": "object",
                "properties": {"requete": {"type": "string"}},
                "required": ["requete"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_stats_agent",
            "description": "Délègue à l'agent spécialisé dans les séries temporelles et statistiques",
            "parameters": {
                "type": "object",
                "properties": {"requete": {"type": "string"}},
                "required": ["requete"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delegate_to_both_agents",
            "description": "Délègue simultanément aux deux agents pour une demande volontairement large (carte ET statistiques)",
            "parameters": {
                "type": "object",
                "properties": {"requete": {"type": "string"}},
                "required": ["requete"],
            },
        },
    },

    {
        "type": "function",
        "function": {
            "name": "delegate_to_jobs_agent",
            "description": "Délègue à l'agent spécialisé dans les calculs longs (percentiles, seuils) et le suivi de jobs",
            "parameters": {
                "type": "object",
                "properties": {"requete": {"type": "string"}},
                "required": ["requete"],
            },
        },
    },
]


def executer_supervisor_stream(prompt, historique, fichier_shp_uploade):
    client = get_client()
    messages = [{"role": "system", "content": SUPERVISOR_PROMPT}]
    messages += [{"role": m["role"], "content": m["content"]} for m in historique]

    try:
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS_SUPERVISOR,
            tool_choice="auto", max_tokens=300,
        )
    except Exception as e:
        logger.error("Erreur routage supervisor: %s", e)
        yield "Désolé, problème technique. Réessayez.", None
        return

    message = response.choices[0].message

    if not message.tool_calls:
        yield message.content or "Pouvez-vous préciser si vous voulez une carte ou des statistiques ?", None
        return

    nom_agent = message.tool_calls[0].function.name
    try:
        args = json.loads(message.tool_calls[0].function.arguments)
        requete = args.get("requete", prompt)
    except Exception:
        requete = prompt

    logger.error("Délégation supervisor vers: %s", nom_agent)

    if nom_agent == "delegate_to_map_agent":
        yield from executer_map_agent(requete, historique, fichier_shp_uploade)

    elif nom_agent == "delegate_to_stats_agent":
        agent = DustStatsAgent()
        yield from agent.run(requete, historique, fichier_shp_uploade)

    elif nom_agent == "delegate_to_both_agents":
        images_combinees = []
        for morceau, image in executer_map_agent(requete, historique, fichier_shp_uploade):
            if image:
                images_combinees += image if isinstance(image, list) else [image]
            else:
                yield morceau, None
        yield "\n\n", None
        agent = DustStatsAgent()
        for morceau, image in agent.run(requete, historique, fichier_shp_uploade):
            if image:
                images_combinees += image if isinstance(image, list) else [image]
            else:
                yield morceau, None
        if images_combinees:
            yield "", images_combinees

    elif nom_agent == "delegate_to_jobs_agent":
        agent = DustJobsAgent()
        yield from agent.run(requete, historique, fichier_shp_uploade)

    else:
        yield "Je n'ai pas pu identifier l'agent adapté à votre demande.", None