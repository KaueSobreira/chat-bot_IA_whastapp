# Chatbot IA

Chatbot inteligente para **WhatsApp** que responde perguntas usando **RAG (Retrieval-Augmented Generation)**. As mensagens são recebidas via webhook da [Evolution API](https://evolution-api.com/) e as respostas são geradas com base em documentos (PDF/TXT) indexados em um banco vetorial.

## Funcionalidades

- **Integração WhatsApp**: recebe e envia mensagens através da Evolution API
- **RAG**: busca em documentos carregados para enriquecer as respostas da IA
- **Histórico de conversa**: memória por sessão (Redis) para diálogos contextuais
- **Documentos**: suporte a PDF e TXT na pasta `rag_files` — são processados, fragmentados e indexados automaticamente no ChromaDB
- **Deploy**: stack completa via Docker Compose (Evolution API, Postgres, Redis, bot)

## Arquitetura

```
┌─────────────┐     webhook      ┌──────────┐     Evolution API     ┌─────────────┐
│  WhatsApp   │ ◄──────────────► │   Bot    │ ◄──────────────────► │ Evolution   │
│   (usuário) │                  │ (FastAPI)│                      │    API      │
└─────────────┘                  └────┬─────┘                      └─────────────┘
                                      │
                    ┌─────────────────┼─────────────────┐
                    │                 │                 │
                    ▼                 ▼                 ▼
             ┌────────────┐   ┌────────────┐   ┌────────────┐
             │  OpenAI    │   │  ChromaDB  │   │   Redis    │
             │ (LLM +     │   │ (vetores)  │   │ (histórico)│
             │ embeddings)│   │            │   │            │
             └────────────┘   └────────────┘   └────────────┘
```

- **Bot (FastAPI)**: expõe o endpoint `/webhook`, orquestra a cadeia RAG e chama a Evolution API para enviar a resposta.
- **LangChain**: chains de recuperação + histórico (contextualização da pergunta e resposta com contexto).
- **ChromaDB**: armazena embeddings dos documentos para busca por similaridade.
- **Redis**: armazena o histórico de mensagens por `session_id` (ex.: número do WhatsApp).
- **Evolution API**: ponte com o WhatsApp (envio/recebimento de mensagens).

## Pré-requisitos

- Python 3.13 (ou conforme `Dockerfile`)
- [Evolution API](https://evolution-api.com/) configurada e conectada ao WhatsApp
- Conta OpenAI (API key) para modelo e embeddings
- Redis (para histórico de conversa)

## Configuração

### 1. Variáveis de ambiente

Copie o exemplo e ajuste:

```bash
cp .env.example .env
```

Principais variáveis (além das do `.env.example`):

| Variável | Descrição |
|----------|-----------|
| `EVOLUTION_API_URL` | URL da Evolution API (ex.: `http://evolution-api:8080`) |
| `EVOLUTION_INSTANCE_NAME` | Nome da instância na Evolution API |
| `AUTHENTICATION_API_KEY` | Chave de API da Evolution |
| `OPENAI_API_KEY` | Chave da API OpenAI |
| `OPENAI_MODEL_NAME` | Modelo de chat (ex.: `gpt-4o-mini`) |
| `OPENAI_MODEL_TEMPERATURE` | Temperatura do modelo (ex.: `0`) |
| `AI_CONTEXTUALIZE_PROMPT` | Prompt do sistema para contextualizar a pergunta com o histórico |
| `AI_SYSTEM_PROMPT` | Prompt do sistema para responder com base no contexto RAG |
| `CACHE_REDIS_URI` | URL do Redis (ex.: `redis://redis:6379/6`) |
| `VECTOR_STORE_PATH` | Pasta onde o ChromaDB persiste os índices (ex.: `vectorstore`) |
| `RAG_FILES_DIR` | Pasta com os arquivos para RAG (ex.: `rag_files`) |

### 2. Documentos para o RAG

Coloque arquivos **PDF** ou **TXT** na pasta `rag_files` (na raiz do projeto). Na primeira execução, o bot:

- Move os arquivos para `rag_files/processed/`
- Carrega, fragmenta (chunks de 1000 caracteres, overlap 200) e gera embeddings
- Persiste os vetores em `VECTOR_STORE_PATH` (ChromaDB)

Só mensagens em **chats individuais** (sem `@g.us`) e que **não sejam enviadas por você** disparam resposta do bot.

## Executando o projeto

### Com Docker Compose (recomendado)

Sobe Evolution API, Postgres, Redis e o bot:

```bash
docker compose up -d
```

O bot fica em `http://localhost:8000`. Configure o webhook da Evolution API para:

`POST http://<host-do-bot>:8000/webhook`

### Sem Docker

1. Instale as dependências:

```bash
pip install -r requirements.txt
```

2. Suba um Redis e configure `CACHE_REDIS_URI` no `.env`.

3. Configure a Evolution API e as variáveis do `.env` (incluindo `EVOLUTION_API_URL` para onde a API estiver acessível).

4. Execute:

```bash
uvicorn app:app --host 0.0.0.0 --port 8000
```

## Estrutura do repositório

```
.
├── app.py           # FastAPI, rota /webhook e invocação da chain RAG
├── chains.py        # Cadeia RAG conversacional (retriever + QA + histórico)
├── config.py        # Carregamento de variáveis de ambiente
├── evolution_api.py # Cliente para enviar mensagens via Evolution API
├── memory.py        # Histórico de sessão (Redis)
├── prompts.py       # Templates de prompt (contextualização e QA)
├── vectorstore.py   # Carregamento de documentos e ChromaDB
├── rag_files/       # Documentos para RAG (PDF/TXT)
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── .env.example
```

## Fluxo de uma mensagem

1. Evolution API recebe a mensagem no WhatsApp e envia um `POST` para `/webhook`.
2. O bot extrai `chat_id` (ex.: número) e o texto da mensagem.
3. Filtra: apenas chats individuais e mensagens que não são “from me”.
4. Invoca a chain RAG com:
   - entrada: texto da mensagem;
   - `session_id`: `chat_id` (para buscar histórico no Redis).
5. A chain:
   - contextualiza a pergunta com o histórico;
   - busca documentos relevantes no ChromaDB;
   - gera a resposta com o LLM usando o contexto retornado;
   - atualiza o histórico no Redis.
6. O bot envia a resposta para o número via Evolution API (`evolution_api.send_whastapp_message`).

## Licença

Uso conforme a licença do projeto.
