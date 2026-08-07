"""Bot de Direct com Follow-Gate — Instagram via Meta Graph API

Fluxo:
1. Monitora comentários nos posts do perfil @ruanferreira.ia
2. Quando detecta uma palavra-gatilho (ex.: IMOVEL, ADVOGADO, TREINO, LOJA),
   envia DM Etapa 1 pedindo confirmação de follow.
3. Se o usuário confirmar que segue, envia DM Etapa 2 com o conteúdo principal.
4. Registra tudo num log simples (JSON lines).

Requisitos:
- Python 3.10+
- requests
- Conta Meta Developer com app configurado (Instagram Graph API)
- Token de acesso de longa duração do Instagram (ver .env)

Status: ESTRUTURA INICIAL — não roda ainda. Precisa configurar o .env e
criar o webhook no Meta Developer Portal.
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("Instale requests: pip install requests")
    raise

# =============================================================================
# CONFIGURAÇÃO
# =============================================================================

BASE_DIR = Path(__file__).parent
SCRIPTS_PATH = BASE_DIR / "scripts.json"
LOG_PATH = BASE_DIR / "log-dms-enviadas.jsonl"
ENV_PATH = BASE_DIR / ".env"

# Carrega variáveis do .env (simples, sem python-dotenv)
def carregar_env():
    env = {}
    if ENV_PATH.exists():
        for linha in ENV_PATH.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                env[chave.strip()] = valor.strip().strip('"').strip("'")
    return env

env = carregar_env()

INSTAGRAM_ACCESS_TOKEN = env.get("INSTAGRAM_ACCESS_TOKEN", "")
INSTAGRAM_ACCOUNT_ID = env.get("INSTAGRAM_ACCOUNT_ID", "")
INTERVALO_POLLING_SEGUNDOS = int(env.get("INTERVALO_POLLING_SEGUNDOS", "60"))

GRAPH_API_BASE = "https://graph.instagram.com/v20.0"


# =============================================================================
# CARREGAR SCRIPTS (palavras-gatilho e mensagens)
# =============================================================================

def carregar_scripts():
    """Lê scripts.json e retorna dict com config geral + scripts por gatilho."""
    with open(SCRIPTS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    config = data.get("configuracao_geral", {})
    scripts_raw = data.get("scripts", {})

    # Indexar por palavra-gatilho (uppercase) pra busca rápida
    por_gatilho = {}
    for chave, script in scripts_raw.items():
        gatilho = script.get("palavra_gatilho", "").upper()
        if gatilho:
            por_gatilho[gatilho] = script

    return config, por_gatilho


# =============================================================================
# FUNÇÕES DA INSTAGRAM GRAPH API
# =============================================================================

def buscar_posts_recentes(limit=10):
    """Busca os posts mais recentes do perfil."""
    url = f"{GRAPH_API_BASE}/{INSTAGRAM_ACCOUNT_ID}/media"
    params = {
        "fields": "id,caption,timestamp",
        "limit": limit,
        "access_token": INSTAGRAM_ACCESS_TOKEN,
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json().get("data", [])


def buscar_comentarios(media_id):
    """Busca comentários de um post específico."""
    url = f"{GRAPH_API_BASE}/{media_id}/comments"
    params = {
        "fields": "id,text,from,timestamp",
        "access_token": INSTAGRAM_ACCESS_TOKEN,
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json().get("data", [])


def verificar_follow(user_id):
    """Verifica se o usuário segue o perfil (via API).

    NOTA: A Instagram Graph API tem limitações pra verificar followers.
    Em produção, isso pode precisar de lógica alternativa (ex.: pedir pro
    usuário clicar num botão que confirma).
    """
    # Placeholder — a verificação real depende de permissões do app
    # Por enquanto retorna True (assume que segue)
    return True


def enviar_dm(user_id, mensagem):
    """Envia uma Direct Message pro usuário via Instagram API.

    NOTA: Requer permissão 'instagram_manage_messages' no app Meta.
    """
    url = f"{GRAPH_API_BASE}/{INSTAGRAM_ACCOUNT_ID}/messages"
    payload = {
        "recipient": {"id": user_id},
        "message": {"text": mensagem},
        "access_token": INSTAGRAM_ACCESS_TOKEN,
    }
    resp = requests.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


def responder_comentario_publico(comment_id, mensagem):
    """Responde publicamente a um comentário."""
    url = f"{GRAPH_API_BASE}/{comment_id}/replies"
    payload = {
        "message": mensagem,
        "access_token": INSTAGRAM_ACCESS_TOKEN,
    }
    resp = requests.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    return resp.json()


# =============================================================================
# LOG
# =============================================================================

def registrar_log(evento):
    """Registra evento no log (JSON lines)."""
    evento["timestamp"] = datetime.now().isoformat()
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(evento, ensure_ascii=False) + "\n")


def ja_processado(comment_id):
    """Verifica se um comentário já foi processado (evita duplicatas)."""
    if not LOG_PATH.exists():
        return False
    with open(LOG_PATH, "r", encoding="utf-8") as f:
        for linha in f:
            try:
                evento = json.loads(linha)
                if evento.get("comment_id") == comment_id:
                    return True
            except json.JSONDecodeError:
                continue
    return False


# =============================================================================
# LOOP PRINCIPAL
# =============================================================================

def processar_comentarios():
    """Loop principal: busca posts, lê comentários, dispara DMs."""
    config, por_gatilho = carregar_scripts()
    dm_etapa_1 = config.get("dm_generica_etapa_1", "")

    posts = buscar_posts_recentes(limit=5)

    for post in posts:
        media_id = post["id"]
        comentarios = buscar_comentarios(media_id)

        for comentario in comentarios:
            comment_id = comentario["id"]
            texto = comentario.get("text", "").upper().strip()
            user_info = comentario.get("from", {})
            user_id = user_info.get("id", "")

            if ja_processado(comment_id):
                continue

            # Verifica se o texto do comentário bate com algum gatilho
            for gatilho, script in por_gatilho.items():
                if gatilho in texto:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                          f"Gatilho '{gatilho}' detectado de {user_id}")

                    # Etapa 1: DM de confirmação de follow
                    try:
                        enviar_dm(user_id, dm_etapa_1)
                        registrar_log({
                            "tipo": "dm_etapa_1",
                            "comment_id": comment_id,
                            "user_id": user_id,
                            "gatilho": gatilho,
                            "post_id": media_id,
                        })
                        print(f"  → DM Etapa 1 enviada")
                    except Exception as e:
                        print(f"  ✗ Erro ao enviar DM Etapa 1: {e}")
                        registrar_log({
                            "tipo": "erro_dm_etapa_1",
                            "comment_id": comment_id,
                            "user_id": user_id,
                            "erro": str(e),
                        })

                    # Etapa 2: verifica follow e envia conteúdo principal
                    if verificar_follow(user_id):
                        conteudo = (script.get("dms", {})
                                    .get("etapa_2_conteudo_principal", {})
                                    .get("mensagem_literal", ""))

                        if conteudo and not conteudo.startswith("[PREENCHER"):
                            try:
                                enviar_dm(user_id, conteudo)
                                registrar_log({
                                    "tipo": "dm_etapa_2",
                                    "comment_id": comment_id,
                                    "user_id": user_id,
                                    "gatilho": gatilho,
                                })
                                print(f"  → DM Etapa 2 enviada (conteúdo principal)")
                            except Exception as e:
                                print(f"  ✗ Erro ao enviar DM Etapa 2: {e}")
                        else:
                            print(f"  ⚠ Etapa 2 com placeholder — conteúdo não enviado")

                    break  # Não processa mais gatilhos pro mesmo comentário


def main():
    """Entry point — roda em loop infinito com polling."""
    print("="*60)
    print("BOT DE DIRECT — Follow-Gate")
    print(f"Perfil: {env.get('INSTAGRAM_ACCOUNT_ID', '(não configurado)')}")
    print(f"Intervalo de polling: {INTERVALO_POLLING_SEGUNDOS}s")
    print(f"Scripts carregados de: {SCRIPTS_PATH}")
    print("="*60)

    if not INSTAGRAM_ACCESS_TOKEN:
        print("\n⚠ INSTAGRAM_ACCESS_TOKEN não configurado no .env")
        print("  O bot não vai funcionar até você configurar.")
        print("  Veja o README.md pra instruções.")
        return

    print("\nIniciando polling...\n")

    while True:
        try:
            processar_comentarios()
        except KeyboardInterrupt:
            print("\nBot encerrado pelo usuário.")
            break
        except Exception as e:
            print(f"\n✗ Erro no loop principal: {e}")
            print(f"  Tentando novamente em {INTERVALO_POLLING_SEGUNDOS}s...")

        time.sleep(INTERVALO_POLLING_SEGUNDOS)


if __name__ == "__main__":
    main()
