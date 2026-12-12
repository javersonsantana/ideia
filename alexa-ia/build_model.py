"""Gera skill-package/interactionModels/custom/pt-BR.json (o que a Alexa entende).

Rode de novo se mudar as frases:  python3 build_model.py
"""
import json
import os

# intent -> jeitos de começar a pergunta. A Alexa exige uma palavra de apoio antes do texto livre.
CARRIERS = {
    "PerguntaIntent": ["me diga", "me fala", "me conta", "pergunta", "responda", "quero saber", "eu quero saber",
                       "fale sobre", "me fale sobre", "pesquise", "procure", "me ajuda com", "me ajude com",
                       "escreva", "crie", "faça", "conte", "me dá", "me dê", "sugira", "calcule", "resuma"],
    "OQueIntent": ["o que", "o que é", "o que são", "o que significa"],
    "ComoIntent": ["como", "como é", "como faz", "como fazer", "como funciona"],
    "QuemIntent": ["quem", "quem é", "quem foi", "quem são"],
    "QualIntent": ["qual", "qual é", "qual a", "qual o"],
    "QuaisIntent": ["quais", "quais são", "quais os", "quais as"],
    "PorQueIntent": ["por que", "por quê", "porque"],
    "QuandoIntent": ["quando", "quando é", "quando foi"],
    "OndeIntent": ["onde", "onde fica", "onde é"],
    "QuantoIntent": ["quanto", "quanto é", "quanto custa", "quanto tempo"],
    "QuantosIntent": ["quantos", "quantas", "quantos são"],
    "ExpliqueIntent": ["explique", "explica", "me explica", "me explique"],
    "TraduzaIntent": ["traduza", "traduz", "como se diz"],
}

intents = [{"name": name, "slots": [{"name": "pergunta", "type": "AMAZON.SearchQuery"}],
            "samples": [c + " {pergunta}" for c in carriers]} for name, carriers in CARRIERS.items()]
intents += [
    {"name": "ContinueIntent", "slots": [], "samples": ["continue", "continua", "fale mais", "fala mais", "e depois",
                                                        "mais detalhes", "explique melhor", "conte mais"]},
    {"name": "AMAZON.HelpIntent", "samples": []},
    {"name": "AMAZON.CancelIntent", "samples": []},
    {"name": "AMAZON.StopIntent", "samples": ["tchau", "obrigado", "valeu", "pode parar", "desligar modo inteligente"]},
    {"name": "AMAZON.NavigateHomeIntent", "samples": []},
    {"name": "AMAZON.FallbackIntent", "samples": []},
]
model = {"interactionModel": {"languageModel": {"invocationName": "modo inteligente", "intents": intents, "types": []}}}

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skill-package", "interactionModels", "custom")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "pt-BR.json"), "w", encoding="utf-8") as f:
    json.dump(model, f, ensure_ascii=False, indent=2)
    f.write("\n")

# conferências simples das regras da Alexa
seen = {}
for i in intents:
    for s in i["samples"]:
        assert s not in seen, f"frase repetida: {s!r} em {i['name']} e {seen[s]}"
        seen[s] = i["name"]
        if "{pergunta}" in s:
            assert s.endswith("{pergunta}") and s.split("{")[0].strip(), s
print(len(intents), "intents,", len(seen), "frases")
