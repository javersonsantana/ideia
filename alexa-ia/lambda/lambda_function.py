"""Skill "Modo Inteligente": a Alexa entende a pergunta e uma IA escreve a resposta.

Fluxo: "Alexa, abrir modo inteligente" -> a pessoa pergunta -> a skill manda a pergunta
(e o histórico da conversa) para a IA -> a Alexa fala a resposta e continua ouvindo.
"""
import json
import logging
import re
import urllib.error
import urllib.request

from ask_sdk_core.dispatch_components import AbstractExceptionHandler, AbstractRequestHandler
from ask_sdk_core.skill_builder import SkillBuilder
from ask_sdk_core.utils import is_intent_name, is_request_type

import config

log = logging.getLogger(__name__)
log.setLevel(logging.INFO)

# A Alexa só entrega texto livre depois de uma palavra de apoio ("como ...", "me diga ...").
# Cada intent tem uma dessas palavras; aqui devolvemos a palavra à pergunta antes de mandar para a IA.
PREFIXES = {
    "PerguntaIntent": "",
    "OQueIntent": "o que",
    "ComoIntent": "como",
    "QuemIntent": "quem",
    "QualIntent": "qual",
    "QuaisIntent": "quais",
    "PorQueIntent": "por que",
    "QuandoIntent": "quando",
    "OndeIntent": "onde",
    "QuantoIntent": "quanto",
    "QuantosIntent": "quantos",
    "ExpliqueIntent": "explique",
    "TraduzaIntent": "traduza",
    "ContinueIntent": "",
}

REPROMPT = "Pode perguntar outra coisa, ou diga parar."
HELP = ("Comece com uma palavra como: me diga, como, por que, qual, quem ou explique. "
        "Por exemplo: me diga uma receita rápida de bolo. O que você quer saber?")


def ask_ai(messages):
    """Manda a conversa para a IA e devolve o texto da resposta."""
    body = {"messages": messages, "max_tokens": config.MAX_TOKENS, "temperature": 0.6}
    if config.PROVIDER == "azure":
        url = (f"{config.AZURE_ENDPOINT.rstrip('/')}/openai/deployments/{config.AZURE_DEPLOYMENT}"
               f"/chat/completions?api-version={config.AZURE_API_VERSION}")
        headers = {"api-key": config.API_KEY}
    else:
        url = f"{config.OPENAI_BASE_URL.rstrip('/')}/chat/completions"
        headers = {"Authorization": "Bearer " + config.API_KEY}
        body["model"] = config.OPENAI_MODEL
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
    with urllib.request.urlopen(req, timeout=config.TIMEOUT_SECONDS) as r:
        data = json.loads(r.read().decode("utf-8"))
    return (data["choices"][0]["message"].get("content") or "").strip()


def for_speech(text):
    """Tira marcações que não fazem sentido em voz e protege os caracteres especiais do SSML."""
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)        # [texto](link) -> texto
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_`#>]+", "", text)
    text = re.sub(r"^\s*[-•]\s+", "", text, flags=re.M)
    text = re.sub(r"\s+", " ", text).strip()
    return text.replace("&", " e ").replace("<", " ").replace("  ", " ").strip()


def answer(handler_input, question):
    """Responde uma pergunta guardando o histórico da conversa na sessão."""
    session = handler_input.attributes_manager.session_attributes
    history = session.get("history", [])
    messages = [{"role": "system", "content": config.SYSTEM_PROMPT}, *history, {"role": "user", "content": question}]
    try:
        reply = ask_ai(messages)
    except urllib.error.HTTPError as e:
        log.error("IA recusou: %s %s", e.code, e.read()[:300])
        speech = ("A inteligência artificial recusou o pedido. "
                  "Confira a chave e o endereço no arquivo de configuração da skill.")
        return handler_input.response_builder.speak(speech).set_should_end_session(True).response
    except Exception as e:   # tempo esgotado ou sem conexão
        log.error("IA não respondeu: %r", e)
        speech = "Demorei demais para pensar nessa. Pode perguntar de novo?"
        return handler_input.response_builder.speak(speech).ask(REPROMPT).response
    if not reply:
        reply = "Não consegui formular uma resposta para isso. Pode perguntar de outro jeito?"
    history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
    session["history"] = history[-2 * config.HISTORY_TURNS:]
    return handler_input.response_builder.speak(for_speech(reply)).ask(REPROMPT).response


class LaunchHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_request_type("LaunchRequest")(handler_input)

    def handle(self, handler_input):
        speech = "Modo inteligente ligado. O que você quer saber?"
        return handler_input.response_builder.speak(speech).ask(HELP).response


class QuestionHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        req = handler_input.request_envelope.request
        return is_request_type("IntentRequest")(handler_input) and req.intent.name in PREFIXES

    def handle(self, handler_input):
        intent = handler_input.request_envelope.request.intent
        slot = (intent.slots or {}).get("pergunta")
        said = (slot.value if slot and slot.value else "").strip()
        if intent.name == "ContinueIntent":
            said = "Continue e fale mais sobre isso."
        if not said:
            return handler_input.response_builder.speak(HELP).ask(HELP).response
        question = (PREFIXES[intent.name] + " " + said).strip()
        log.info("Pergunta: %s", question)
        return answer(handler_input, question)


class HelpHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_intent_name("AMAZON.HelpIntent")(handler_input) or is_intent_name("AMAZON.FallbackIntent")(handler_input)

    def handle(self, handler_input):
        speech = HELP
        if is_intent_name("AMAZON.FallbackIntent")(handler_input):
            speech = "Não peguei a pergunta. " + HELP
        return handler_input.response_builder.speak(speech).ask(HELP).response


class StopHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return (is_intent_name("AMAZON.CancelIntent")(handler_input)
                or is_intent_name("AMAZON.StopIntent")(handler_input)
                or is_intent_name("AMAZON.NavigateHomeIntent")(handler_input))

    def handle(self, handler_input):
        return handler_input.response_builder.speak("Modo inteligente desligado. Até mais!").set_should_end_session(True).response


class SessionEndedHandler(AbstractRequestHandler):
    def can_handle(self, handler_input):
        return is_request_type("SessionEndedRequest")(handler_input)

    def handle(self, handler_input):
        return handler_input.response_builder.response


class ErrorHandler(AbstractExceptionHandler):
    def can_handle(self, handler_input, exception):
        return True

    def handle(self, handler_input, exception):
        log.error("Erro na skill: %r", exception, exc_info=True)
        speech = "Tive um problema aqui. Pode repetir a pergunta?"
        return handler_input.response_builder.speak(speech).ask(REPROMPT).response


sb = SkillBuilder()
sb.add_request_handler(LaunchHandler())
sb.add_request_handler(QuestionHandler())
sb.add_request_handler(HelpHandler())
sb.add_request_handler(StopHandler())
sb.add_request_handler(SessionEndedHandler())
sb.add_exception_handler(ErrorHandler())
lambda_handler = sb.lambda_handler()
