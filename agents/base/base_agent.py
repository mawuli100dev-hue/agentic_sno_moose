# agents/base/base_agent.py

import json

from agents.base.config import MODEL, get_client, logger

MAX_TOOL_CALLS = 5


class BaseAgent:
    system_prompt = ""
    progress_message = "Traitement en cours...\n\n"
    success_message = "\n\nLe traitement a été effectué avec succès."
    failure_message = "\n\nJe n'ai pas pu traiter cette demande, reformulez votre requête."
    context_error_message = "Je n'ai pas pu lire le fichier joint."

    tool_schemas_provider = staticmethod(lambda: [])
    tool_runner = staticmethod(lambda tool_call, context=None: ("", None))
    context_loader = staticmethod(lambda uploaded: None)

    def __init__(self, client=None, model=None):
        self.client = client or get_client()
        self.model = model or MODEL

    def build_messages(self, historique, fichier_shp_uploade):
        messages = [{"role": "system", "content": self.system_prompt}]
        return messages + [{"role": m["role"], "content": m["content"]} for m in historique]

    def load_context(self, fichier_shp_uploade):
        return self.context_loader(fichier_shp_uploade)

    def build_tools(self):
        return self.tool_schemas_provider()

    def execute_tool_call(self, tool_call, context=None):
        return self.tool_runner(tool_call, context)

    def run(self, prompt, historique, fichier_shp_uploade):
        messages = self.build_messages(historique, fichier_shp_uploade)
        context = None

        if fichier_shp_uploade is not None:
            try:
                context = self.load_context(fichier_shp_uploade)
            except Exception as e:
                logger.error("Erreur chargement du contexte: %s", e)
                yield self.context_error_message, None
                return

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=self.build_tools(),
                tool_choice="auto",
                max_tokens=800,
            )
        except Exception as e:
            logger.error("Erreur appel LLM: %s", e)
            yield "Désolé, je rencontre un problème technique en ce moment. Réessayez dans un instant.", None
            return

        message = response.choices[0].message

        if not message.tool_calls:
            try:
                stream = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    stream=True,
                    max_tokens=600,
                )
                for chunk in stream:
                    delta = chunk.choices[0].delta.content or ""
                    yield delta, None
            except Exception as e:
                logger.error("Erreur streaming: %s", e)
                yield "Désolé, je n'ai pas pu traiter votre demande. Réessayez en reformulant.", None
            return

        resultats_images = []
        messages.append(message.model_dump())

        for tool_call in message.tool_calls[:MAX_TOOL_CALLS]:
            yield self.progress_message, None
            try:
                contenu_pour_llm, chemin_image = self.execute_tool_call(tool_call, context=context)
            except Exception as e:
                logger.error("Erreur execute_tool_call: %s", e, exc_info=True)
                contenu_pour_llm, chemin_image = "Une erreur technique est survenue.", None
            if chemin_image is not None:
                resultats_images.append(chemin_image)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps({"status": contenu_pour_llm}),
            })

        try:
            stream_final = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                stream=True,
                max_tokens=400,
            )
            images_envoyees = False
            for chunk in stream_final:
                delta = chunk.choices[0].delta.content or ""
                if delta and not images_envoyees and resultats_images:
                    yield delta, resultats_images
                    images_envoyees = True
                else:
                    yield delta, None
        except Exception as e:
            logger.error("Erreur streaming final: %s", e)
            if resultats_images:
                yield self.success_message, resultats_images
            else:
                yield self.failure_message, None