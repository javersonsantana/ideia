"""Configuração da IA que responde pela Alexa.

ATENÇÃO: este arquivo no GitHub fica só com os valores de exemplo abaixo.
A chave verdadeira você cola apenas no editor de código do console da Alexa
(aba "Code"). Nunca salve a chave real em um repositório público.
"""

# "azure"  -> Azure OpenAI (usa os créditos do Azure)
# "openai" -> OpenAI ou qualquer serviço compatível com a API da OpenAI
PROVIDER = "azure"

API_KEY = "COLE_SUA_CHAVE_AQUI"

# --- Azure OpenAI ---
# Endereço do recurso, como aparece em "Chaves e Ponto de Extremidade".
AZURE_ENDPOINT = "https://SEU-RECURSO.openai.azure.com"
# Nome que você deu à implantação do modelo (não é o nome do modelo).
AZURE_DEPLOYMENT = "gpt-4o-mini"
AZURE_API_VERSION = "2024-10-21"

# --- OpenAI ou compatível (só usado se PROVIDER = "openai") ---
OPENAI_BASE_URL = "https://api.openai.com/v1"
OPENAI_MODEL = "gpt-4o-mini"

# A Alexa desiste se a skill demorar mais de 8 segundos, então a IA tem menos que isso.
TIMEOUT_SECONDS = 6.5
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
