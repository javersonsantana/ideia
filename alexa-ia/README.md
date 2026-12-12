# Modo Inteligente (skill da Alexa com IA)

Skill da Alexa em português: a Alexa entende a pergunta, uma IA (Azure OpenAI ou OpenAI) escreve a
resposta e a Alexa fala. A conversa continua aberta e a IA lembra das últimas trocas.

```
"Alexa, abrir modo inteligente"
"Modo inteligente ligado. O que você quer saber?"
"por que o céu é azul"
"O céu é azul porque..."
"fale mais"
```

## O que a Alexa permite (e o que não permite)

- A skill precisa ser aberta pelo nome ("Alexa, abrir modo inteligente"). Não dá para trocar as respostas
  padrão da Alexa por uma IA; depois de aberta, a conversa segue sem repetir o nome.
- A Alexa só entrega texto livre depois de uma palavra de apoio. Por isso as perguntas começam com
  "me diga", "como", "por que", "qual", "quem", "explique", "traduza" etc. Para continuar: "fale mais".
- A Alexa desiste se a skill demorar mais de 8 segundos. A IA tem 6,5 segundos e responde curto.

## Arquivos

| Arquivo | Para que serve |
|---|---|
| `lambda/lambda_function.py` | O código da skill |
| `lambda/config.py` | Chave, endereço da IA e o "jeito de falar" do assistente |
| `lambda/requirements.txt` | Dependência da Alexa |
| `skill-package/interactionModels/custom/pt-BR.json` | As frases que a Alexa entende (gerado por `build_model.py`) |
| `skill-package/skill.json` | Nome e descrição da skill |

## Instalação (grátis, pelo navegador do computador)

1. **Conta:** entre em https://developer.amazon.com/alexa/console/ask com a **mesma conta Amazon** das suas
   caixas Alexa.
2. **Criar a skill:** Create Skill → nome `Modo Inteligente` → idioma **Portuguese (BR)** → tipo **Other** →
   modelo **Custom** → hospedagem **Alexa-hosted (Python)** → **Start from Scratch**.
3. **Frases:** aba **Build** → Interaction Model → **JSON Editor** → apague tudo, cole o conteúdo de
   `skill-package/interactionModels/custom/pt-BR.json` → **Save** → **Build skill**.
4. **Código:** aba **Code** → substitua `lambda_function.py` e `requirements.txt` pelos daqui e crie o
   arquivo `config.py` com o conteúdo daqui.
5. **Chave da IA:** ainda na aba Code, edite `config.py` e preencha `API_KEY`, `AZURE_ENDPOINT` e
   `AZURE_DEPLOYMENT` (veja abaixo). **Save** → **Deploy**.
6. **Testar:** aba **Test** → mude para **Development** → digite ou fale `abrir modo inteligente`.

Com a skill em Development, ela já funciona nas suas caixas Alexa que usam a mesma conta. Não precisa
publicar na loja.

## Onde pegar os dados do Azure OpenAI

1. No portal do Azure, crie um recurso **Azure OpenAI**.
2. No Azure AI Foundry, implante um modelo rápido (por exemplo `gpt-4o-mini`) e anote o **nome da implantação**.
3. Em **Chaves e Ponto de Extremidade**, copie a **chave** e o **endpoint**
   (algo como `https://seu-recurso.openai.azure.com`).

Para usar a OpenAI direta, mude `PROVIDER = "openai"` e preencha `API_KEY` e `OPENAI_MODEL`.

## Cuidado com a chave

Este repositório é público. O `config.py` daqui tem só valores de exemplo: a chave verdadeira vai
**apenas** no editor da aba Code do console da Alexa, nunca no GitHub.

## Testes

O código foi testado localmente com pedidos falsos da Alexa e um servidor falso no lugar da IA:
abertura, pergunta, continuação com histórico, pergunta vazia, IA lenta, chave recusada e parar.
Ainda **não** foi testado no console da Alexa nem com uma chave real do Azure.

## Mudar as frases

Edite `build_model.py`, rode `python3 build_model.py` e cole o JSON novo no JSON Editor da aba Build.
