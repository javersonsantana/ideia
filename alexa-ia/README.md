# Modo Inteligente (skill da Alexa com IA)

Skill da Alexa em português: a Alexa entende a pergunta, uma IA escreve a resposta e a Alexa fala,
dizendo antes qual IA usou ("Usando o Gemini."). Dá para cadastrar várias IAs: se uma falhar ou ficar
sem crédito, a skill passa para a seguinte. A conversa continua aberta e a IA lembra das últimas trocas.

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
| `lambda/lambda_function.py` | O código da skill (sem bibliotecas externas) |
| `lambda/config.py` | ID da skill, lista de IAs com chave e endereço, e o "jeito de falar" do assistente |
| `skill-package/interactionModels/custom/pt-BR.json` | As frases que a Alexa entende (gerado por `build_model.py`) |
| `skill-package/skill.json` | Nome e descrição da skill |

## Instalação (pelo navegador do computador)

Desde 8 de dezembro de 2026 a Amazon não deixa mais criar skills novas com a hospedagem "Alexa-hosted".
O código precisa rodar em uma hospedagem sua; aqui usamos o AWS Lambda, o caminho padrão da Amazon.
O Lambda tem uma cota gratuita mensal que sobra para uso em casa, mas a conta AWS pede um cartão.

**A. Criar a skill**

1. Entre em https://developer.amazon.com/alexa/console/ask com a **mesma conta Amazon** das suas caixas Alexa.
2. Create Skill → nome `Modo Inteligente` → idioma **Portuguese (BR)** → tipo **Other** → modelo **Custom** →
   hospedagem **Provision your own** → **Start from Scratch**.
3. Aba **Build** → Interaction Model → **JSON Editor** → apague tudo, cole o conteúdo de
   `skill-package/interactionModels/custom/pt-BR.json` → **Save**.
4. Em **Endpoint**, copie o **Your Skill ID** (começa com `amzn1.ask.skill.`). Deixe essa aba aberta.

**B. Criar a função no AWS Lambda**

5. Entre em https://console.aws.amazon.com/lambda (crie a conta AWS se não tiver).
6. No canto superior direito, escolha a região **N. Virginia (us-east-1)**.
7. Create function → **Author from scratch** → nome `modo-inteligente` → Runtime **Python 3.12** ou mais novo → Create.
8. No editor de código, substitua o conteúdo de `lambda_function.py` pelo daqui. Crie um arquivo novo
   chamado `config.py`, ao lado dele, com o conteúdo daqui.
9. No `config.py`, preencha `SKILL_ID` com o ID copiado no passo 4 e a `chave` (e o `modelo`) de cada IA
   que você quer usar. Clique em **Deploy**.
10. Aba **Configuration** → General configuration → Edit → **Timeout: 10 segundos** → Save.
11. **Add trigger** → **Alexa** (Alexa Skills Kit) → cole o Skill ID → Add.
12. Copie o **Function ARN**, no topo da página (começa com `arn:aws:lambda:`).

**C. Ligar a skill à função**

13. De volta ao console da Alexa, em **Endpoint**: escolha **AWS Lambda ARN**, cole o ARN em
    **Default Region** → **Save** → **Build skill**.
14. Aba **Test** → mude para **Development** → digite ou fale `abrir modo inteligente`.

Com a skill em Development, ela já funciona nas suas caixas Alexa que usam a mesma conta. Não precisa
publicar na loja.

## Várias IAs, uma depois da outra

Em `config.py`, a lista `PROVIDERS` fica na ordem de preferência. A skill tenta a primeira IA com chave;
se ela recusar (sem crédito, limite estourado, chave errada) ou demorar, tenta a seguinte, tudo dentro
dos 6,5 segundos. Uma IA que falhou fica 10 minutos de fora para não atrasar as próximas respostas.

| IA | Custo | Onde pegar a chave |
|---|---|---|
| Azure OpenAI | créditos da conta Microsoft | portal do Azure: recurso "Azure OpenAI", implantar um modelo, "Chaves e Ponto de Extremidade" |
| Google Gemini | tem camada gratuita | Google AI Studio |
| Groq | tem camada gratuita | painel do Groq |
| Grok (xAI, do X) | paga por uso | console da xAI (a assinatura do X não inclui) |
| OpenAI | paga por uso | painel da OpenAI (o ChatGPT Plus não inclui) |
| Claude | paga por uso | painel da Anthropic |

`ANNOUNCE` controla o aviso de qual IA respondeu: `"sempre"`, `"troca"` (só no começo da conversa e
quando a IA muda) ou `"nunca"`.

## Cuidado com a chave

Este repositório é público. O `config.py` daqui tem só valores de exemplo: as chaves verdadeiras vão
**apenas** no editor de código da função no AWS Lambda, nunca no GitHub.

## Testes

O código foi testado localmente com pedidos falsos da Alexa e um servidor falso no lugar da IA:
abertura, pergunta, continuação com histórico, aviso de qual IA respondeu, troca para a IA seguinte
quando a primeira recusa ou demora, todas falhando, nenhuma chave e parar.
Ainda **não** foi testado no console da Alexa, no AWS Lambda nem com chaves reais: os endereços de cada serviço
estão em `config.py` e podem precisar de ajuste.

## Mudar as frases

Edite `build_model.py`, rode `python3 build_model.py` e cole o JSON novo no JSON Editor da aba Build.
