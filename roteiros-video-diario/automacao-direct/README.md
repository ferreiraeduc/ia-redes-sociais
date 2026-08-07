# automacao-direct

Ferramenta interna (mini-ManyChat) pra disparar DMs no Instagram a partir de palavras-gatilho
comentadas nos posts. Sem dependência externa (sem InstaMagic, sem ManyChat).

## Estrutura da pasta

```
automacao-direct/
├── bot.py                 ← código principal do bot (Python)
├── scripts.json           ← banco de dados de fluxos (1 entrada por post)
├── .env.exemplo           ← modelo do .env (copiar e preencher)
├── .env                   ← tokens reais (NÃO versionar)
├── requirements.txt       ← dependências Python
├── log-dms-enviadas.jsonl ← log de DMs enviadas (criado automaticamente)
└── README.md              ← este arquivo
```

## Como funciona

1. O bot roda em loop (polling a cada 60s por padrão).
2. Busca os 5 posts mais recentes do perfil via Instagram Graph API.
3. Lê os comentários de cada post.
4. Se um comentário contém uma palavra-gatilho registrada em `scripts.json`:
   - Envia DM Etapa 1 (confirmação de follow — frase genérica, igual pra todos).
   - Verifica se o usuário segue o perfil.
   - Se segue: envia DM Etapa 2 (conteúdo principal, específico do nicho).
5. Registra tudo em `log-dms-enviadas.jsonl` pra evitar duplicatas.

## Configuração passo a passo

### 1. Criar App no Meta Developer Portal

1. Acesse https://developers.facebook.com/ e crie um app tipo "Business".
2. Adicione o produto "Instagram Graph API".
3. Solicite as permissões:
   - `instagram_basic`
   - `instagram_manage_comments`
   - `instagram_manage_messages`
   - `pages_manage_metadata`
4. Conecte a Page do Facebook vinculada ao Instagram profissional.
5. Gere um token de acesso de longa duração (60 dias).

### 2. Configurar o .env

```bash
cp .env.exemplo .env
```

Preencha:
- `INSTAGRAM_ACCESS_TOKEN` — token gerado no passo anterior.
- `INSTAGRAM_ACCOUNT_ID` — ID numérico da conta (não o @username).
- `INTERVALO_POLLING_SEGUNDOS` — 60 (padrão, não baixar pra menos de 30).

### 3. Instalar dependências

```bash
pip install -r requirements.txt
```

### 4. Rodar o bot

```bash
python bot.py
```

O bot mostra no terminal cada gatilho detectado e cada DM enviada.
Pra parar: Ctrl+C.

## Como adicionar um novo fluxo

Quando um roteiro novo é gerado, automaticamente é criada uma entrada em
`scripts.json` com placeholder na Etapa 2. Pra ativar:

1. Abra `scripts.json`.
2. Encontre a entrada (ex.: `"04-ecommerce"`).
3. Substitua o `[PREENCHER ...]` pela mensagem real que vai no Direct.
4. Salve. O bot já vai usar na próxima rodada de polling.

## Limitações atuais

- **Follow-gate simplificado**: a verificação de follow via API tem limitações.
  Em produção, pode ser necessário usar lógica de botão (o usuário clica
  "Estou seguindo" e o bot confia — similar ao ManyChat).
- **Polling, não webhook**: o bot verifica a cada X segundos. Pra tempo real,
  futuramente podemos migrar pra webhook (Meta envia evento pro nosso server).
- **Precisa ficar rodando**: se o bot parar, para de processar. Pra produção,
  colocar num servidor (VPS barata ou até Render/Railway free tier).

## Evolução futura

- [ ] Migrar pra webhook (tempo real, sem polling)
- [ ] Dashboard web pra ver DMs enviadas e stats
- [ ] Etapa 3 (follow-up Ferreira Mídia IA) quando a copy estiver pronta
- [ ] Renovação automática do token (antes de expirar em 60 dias)
