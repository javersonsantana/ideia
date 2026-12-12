"""Configuração das IAs que respondem pela Alexa.

ATENÇÃO: este arquivo no GitHub fica só com os valores de exemplo abaixo.
As chaves verdadeiras você cola apenas no editor de código da função no AWS Lambda.
Nunca salve uma chave real em um repositório público.
"""

# ID da sua skill (começa com "amzn1.ask.skill."), copiado do console da Alexa.
# Com ele preenchido, o código recusa pedidos que não venham da sua skill.
SKILL_ID = ""

# Lista de IAs, na ordem de preferência. A skill tenta a primeira; se ela falhar
# (sem crédito, limite estourado, chave errada, demorou demais), passa para a seguinte.
# Uma IA com a chave vazia ("") é ignorada, então deixe vazias as que você não usa.
#
#   nome   -> como a Alexa fala o nome da IA ("Usando o Gemini.")
#   tipo   -> "azure" (Azure OpenAI) ou "openai" (OpenAI e serviços compatíveis)
#   chave  -> a chave de API
#   modelo -> o nome do modelo, como aparece no painel do serviço
PROVIDERS = [
    {   # Azure OpenAI: usa os créditos da conta Microsoft
        "nome": "o GPT da Microsoft",
        "tipo": "azure",
        "chave": "",
        "endereco": "https://SEU-RECURSO.openai.azure.com",   # em "Chaves e Ponto de Extremidade"
        "modelo": "gpt-4o-mini",                               # o nome da IMPLANTAÇÃO que você criou
        "versao": "2024-10-21",
    },
    {   # Google Gemini: tem camada gratuita (chave no Google AI Studio)
        "nome": "o Gemini",
        "tipo": "openai",
        "chave": "",
        "endereco": "https://generativelanguage.googleapis.com/v1beta/openai",
        "modelo": "NOME_DO_MODELO",   # escolha um modelo rápido ("flash") da lista do AI Studio
    },
    {   # Groq (com Q, não é o Grok do X): tem camada gratuita e é bem rápido
        "nome": "o Groq",
        "tipo": "openai",
        "chave": "",
        "endereco": "https://api.groq.com/openai/v1",
        "modelo": "NOME_DO_MODELO",   # escolha um da lista do painel do Groq
    },
    {   # Grok, da xAI (a empresa do X): paga por uso; a assinatura do X não inclui a API
        "nome": "o Grok",
        "tipo": "openai",
        "chave": "",
        "endereco": "https://api.x.ai/v1",
        "modelo": "NOME_DO_MODELO",   # escolha um modelo rápido da lista do console da xAI
    },
    {   # OpenAI direta: paga por uso (a assinatura do ChatGPT Plus não inclui)
        "nome": "o GPT da OpenAI",
        "tipo": "openai",
        "chave": "",
        "endereco": "https://api.openai.com/v1",
        "modelo": "gpt-4o-mini",
    },
    {   # Claude: paga por uso, pelo endereço compatível com a API da OpenAI
        "nome": "o Claude",
        "tipo": "openai",
        "chave": "",
        "endereco": "https://api.anthropic.com/v1",
        "modelo": "NOME_DO_MODELO",   # escolha um modelo rápido ("haiku") da lista da Anthropic
    },
]

# Quando a Alexa diz qual IA está usando, antes da resposta:
#   "sempre" -> em toda resposta
#   "troca"  -> na primeira resposta da conversa e sempre que a IA mudar
#   "nunca"  -> não diz
ANNOUNCE = "sempre"

# A Alexa desiste se a skill demorar mais de 8 segundos. Este é o tempo total para
# tentar todas as IAs da lista, uma depois da outra.
TIMEOUT_SECONDS = 6.5
# Depois de uma falha, a IA fica de fora por este tempo, para não atrasar as próximas respostas.
COOLDOWN_SECONDS = 600
# Respostas curtas são mais rápidas e mais agradáveis de ouvir.
MAX_TOKENS = 220
# Quantas trocas anteriores da conversa a IA lembra dentro da mesma sessão.
HISTORY_TURNS = 5

SYSTEM_PROMPT = (
    "Você é um assistente de voz em português do Brasil, falando por uma caixa de som Alexa. "
    "Responda de forma direta, correta e natural, como uma pessoa conversando. "
    "Use no máximo três frases curtas, a menos que peçam mais detalhes. "
    "Sua resposta será lida em voz alta: não use listas, títulos, asteriscos, emojis nem links. "
    "Escreva números e unidades de um jeito fácil de falar. "
    "Se não souber ou não tiver certeza, diga isso claramente em vez de inventar."
)
