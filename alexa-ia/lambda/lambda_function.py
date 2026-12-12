"""Skill "Modo Inteligente": a Alexa entende a pergunta e uma IA escreve a resposta.

Fluxo: "Alexa, abrir modo inteligente" -> a pessoa pergunta -> a skill manda a pergunta
(e o histórico da conversa) para a IA -> a Alexa fala a resposta e continua ouvindo.
"""
import json
import logging
import re
import time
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


def call_provider(prov, messages, timeout):
    """Manda a conversa para uma IA e devolve o texto da resposta."""
    body = {"messages": messages, "max_tokens": config.MAX_TOKENS, "temperature": 0.6}
    base = prov["endereco"].rstrip("/")
    if prov["tipo"] == "azure":
        url = f"{base}/openai/deployments/{prov['modelo']}/chat/completions?api-version={prov['versao']}"
        headers = {"api-key": prov["chave"]}
    else:
        url = f"{base}/chat/completions"
        headers = {"Authorization": "Bearer " + prov["chave"]}
        body["model"] = prov["modelo"]
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8"))
    return (data["choices"][0]["message"].get("content") or "").strip()


# IA -> até quando ela fica de fora depois de falhar (vale enquanto a skill estiver "quente").
_resting = {}


def ask_ai(messages):
    """Tenta as IAs da lista em ordem. Devolve (resposta, nome da IA) ou (None, None)."""
    active = [p for p in config.PROVIDERS if p.get("chave")]
    now = time.time()
    ready = [p for p in active if _resting.get(p["nome"], 0) <= now] or active   # se todas falharam, tenta de novo
    deadline = now + config.TIMEOUT_SECONDS
    for n, prov in enumerate(ready):
        left = deadline - time.time()
        if left < 1:
            break
        last = n == len(ready) - 1
        # quem não é a última IA não pode gastar todo o tempo: precisa sobrar para a próxima
        timeout = left if last else max(1.0, left * 0.6)
        try:
            reply = call_provider(prov, messages, timeout)
            if reply:
                return reply, prov["nome"]
            log.warning("%s devolveu resposta vazia", prov["nome"])
        except urllib.error.HTTPError as e:
            log.error("%s recusou: %s %s", prov["nome"], e.code, e.read()[:300])
        except Exception as e:   # tempo esgotado ou sem conexão
            log.error("%s não respondeu: %r", prov["nome"], e)
        _resting[prov["nome"]] = time.time() + config.COOLDOWN_SECONDS
    return None, None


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
    if not any(p.get("chave") for p in config.PROVIDERS):
        speech = "Ainda não tem nenhuma inteligência artificial configurada. Coloque uma chave no arquivo de configuração da skill."
        return handler_input.response_builder.speak(speech).set_should_end_session(True).response
    messages = [{"role": "system", "content": config.SYSTEM_PROMPT}, *history, {"role": "user", "content": question}]
    reply, name = ask_ai(messages)
    if not reply:
        speech = "Nenhuma inteligência artificial conseguiu responder agora. Pode perguntar de novo?"
        return handler_input.response_builder.speak(speech).ask(REPROMPT).response
    history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
    session["history"] = history[-2 * config.HISTORY_TURNS:]
    # diz qual IA respondeu: sempre, só quando muda, ou nunca
    intro = ""
    if config.ANNOUNCE == "sempre" or (config.ANNOUNCE == "troca" and session.get("ia") != name):
        intro = f"Usando {name}. "
    session["ia"] = name
    return handler_input.response_builder.speak(intro + for_speech(reply)).ask(REPROMPT).response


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
