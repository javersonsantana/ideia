"""Skill "Modo Inteligente": a Alexa entende a pergunta e uma IA escreve a resposta.

Fluxo: "Alexa, abrir modo inteligente" -> a pessoa pergunta -> a skill manda a pergunta
(e o histórico da conversa) para a IA -> a Alexa fala a resposta e continua ouvindo.

Este arquivo não depende de nenhuma biblioteca externa: funciona colado direto em uma
função AWS Lambda (Python), junto com o config.py.
"""
import json
import logging
import re
import time
import urllib.error
import urllib.request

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


def speak(text, session, end=False, reprompt=REPROMPT):
    """Monta a resposta no formato que a Alexa espera."""
    response = {"outputSpeech": {"type": "SSML", "ssml": f"<speak>{text}</speak>"}, "shouldEndSession": end}
    if not end:
        response["reprompt"] = {"outputSpeech": {"type": "SSML", "ssml": f"<speak>{reprompt}</speak>"}}
    return {"version": "1.0", "sessionAttributes": session, "response": response}


def answer(session, question):
    """Responde uma pergunta guardando o histórico da conversa na sessão."""
    history = session.get("history", [])
    if not any(p.get("chave") for p in config.PROVIDERS):
        return speak("Ainda não tem nenhuma inteligência artificial configurada. "
                     "Coloque uma chave no arquivo de configuração da skill.", session, end=True)
    messages = [{"role": "system", "content": config.SYSTEM_PROMPT}, *history, {"role": "user", "content": question}]
    reply, name = ask_ai(messages)
    if not reply:
        return speak("Nenhuma inteligência artificial conseguiu responder agora. Pode perguntar de novo?", session)
    history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
    session["history"] = history[-2 * config.HISTORY_TURNS:]
    # diz qual IA respondeu: sempre, só quando muda, ou nunca
    intro = ""
    if config.ANNOUNCE == "sempre" or (config.ANNOUNCE == "troca" and session.get("ia") != name):
        intro = f"Usando {name}. "
    session["ia"] = name
    return speak(intro + for_speech(reply), session)


def handle(event):
    session = dict((event.get("session") or {}).get("attributes") or {})
    req = event.get("request") or {}
    kind = req.get("type")
    if kind == "LaunchRequest":
        return speak("Modo inteligente ligado. O que você quer saber?", session, reprompt=HELP)
    if kind == "SessionEndedRequest":
        return {"version": "1.0", "response": {}}
    if kind != "IntentRequest":
        return speak(HELP, session, reprompt=HELP)
    intent = req.get("intent") or {}
    name = intent.get("name", "")
    if name in ("AMAZON.StopIntent", "AMAZON.CancelIntent", "AMAZON.NavigateHomeIntent"):
        return speak("Modo inteligente desligado. Até mais!", session, end=True)
    if name == "AMAZON.FallbackIntent":
        return speak("Não peguei a pergunta. " + HELP, session, reprompt=HELP)
    if name not in PREFIXES:   # inclui AMAZON.HelpIntent
        return speak(HELP, session, reprompt=HELP)
    said = (((intent.get("slots") or {}).get("pergunta") or {}).get("value") or "").strip()
    if name == "ContinueIntent":
        said = "Continue e fale mais sobre isso."
    if not said:
        return speak(HELP, session, reprompt=HELP)
    question = (PREFIXES[name] + " " + said).strip()
    log.info("Pergunta: %s", question)
    return answer(session, question)


def lambda_handler(event, context):
    """Ponto de entrada do AWS Lambda."""
    # Só aceita pedidos da sua skill, se o ID dela estiver preenchido no config.py.
    app_id = (((event.get("session") or {}).get("application") or {}).get("applicationId")
              or (((event.get("context") or {}).get("System") or {}).get("application") or {}).get("applicationId"))
    if config.SKILL_ID and app_id != config.SKILL_ID:
        log.error("Pedido de outra skill recusado: %s", app_id)
        raise ValueError("skill não autorizada")
    try:
        return handle(event)
    except Exception as e:
        log.error("Erro na skill: %r", e, exc_info=True)
        return speak("Tive um problema aqui. Pode repetir a pergunta?", {})
