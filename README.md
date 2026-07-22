# Agentic Sno Moose

## Architecture

- agent/config.py : configuration globale, client OpenAI/OpenRouter et chemins de sortie.
- agent/prompts.py : prompts système et contextes réutilisables.
- agent/tools.py : schémas d’outils, appels API métier et génération de cartes.
- agent/runtime.py : moteur d’exécution du flux agent et point d’entrée principal.
- ui/app_streamlit.py : interface Streamlit.

## Ajouter un nouvel agent

1. Créer un nouveau module dans le package agent.
2. Réutiliser les composants existants : prompts, outils, runtime.
3. Ajouter un point d’entrée similaire à executer_agent_stream.
4. Brancher l’interface si nécessaire.
