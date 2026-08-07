"""Notificador Telegram — envia roteiros pro celular do Ruan.

Uso:
    python notificador.py                  → envia TODOS os roteiros do dia atual
    python notificador.py 04-08-2026       → envia roteiros de uma data específica
    python notificador.py --ultimo         → envia só o último roteiro gerado

Também pode ser chamado como módulo por outros scripts:
    from notificador import enviar_roteiro
    enviar_roteiro("caminho/para/roteiro.txt")
"""

import json
import sys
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

TELEGRAM_BOT_TOKEN = "8904546634:AAHOb1HFu1xzi-QYVsOy10WC5JEdplgLNTw"
TELEGRAM_CHAT_ID = "892585802"

BASE_DIR = Path(__file__).parent.parent  # roteiros-video-diario/
TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


# =============================================================================
# FUNÇÕES DE ENVIO
# =============================================================================

def enviar_mensagem(texto, parse_mode="Markdown"):
    """Envia uma mensagem via Telegram. Quebra em pedaços se for muito longa."""
    MAX_LEN = 4000  # Telegram aceita 4096, deixo margem

    pedacos = []
    while len(texto) > MAX_LEN:
        corte = texto[:MAX_LEN].rfind("\n")
        if corte == -1:
            corte = MAX_LEN
        pedacos.append(texto[:corte])
        texto = texto[corte:].lstrip("\n")
    pedacos.append(texto)

    for pedaco in pedacos:
        payload = {
            "chat_id": TELEGRAM_CHAT_ID,
            "text": pedaco,
            "parse_mode": parse_mode,
        }
        resp = requests.post(f"{TELEGRAM_API}/sendMessage", json=payload, timeout=15)
        if not resp.ok:
            # Tenta sem parse_mode se der erro de formatação
            payload.pop("parse_mode")
            resp = requests.post(f"{TELEGRAM_API}/sendMessage", json=payload, timeout=15)
        time.sleep(0.5)  # Evita rate limit

    return True


def formatar_roteiro(caminho_roteiro):
    """Lê um roteiro.txt e formata pra ficar bonito no Telegram."""
    path = Path(caminho_roteiro)
    conteudo = path.read_text(encoding="utf-8")

    # Pega o nome da pasta como identificador
    pasta_tema = path.parent.name
    pasta_dia = path.parent.parent.name

    header = f"🎬 *ROTEIRO — {pasta_dia}*\n📁 _{pasta_tema}_\n{'─' * 30}\n\n"

    return header + conteudo


def enviar_roteiro(caminho_roteiro):
    """Formata e envia um roteiro pro Telegram."""
    texto = formatar_roteiro(caminho_roteiro)
    return enviar_mensagem(texto)


def enviar_roteiros_do_dia(data=None):
    """Envia todos os roteiros de um dia específico (ou de hoje)."""
    if data is None:
        data = datetime.now().strftime("%d-%m-%Y")

    pasta_dia = BASE_DIR / data

    if not pasta_dia.exists():
        print(f"Pasta {data} não encontrada.")
        return False

    roteiros = sorted(pasta_dia.glob("*/roteiro.txt"))

    if not roteiros:
        print(f"Nenhum roteiro encontrado em {data}.")
        return False

    # Envia header do dia
    enviar_mensagem(f"📅 *Roteiros do dia {data}*\n\nTotal: {len(roteiros)} roteiros")
    time.sleep(1)

    # Envia cada roteiro
    for i, roteiro in enumerate(roteiros, 1):
        print(f"Enviando {i}/{len(roteiros)}: {roteiro.parent.name}")
        enviar_roteiro(roteiro)
        time.sleep(1)  # Pausa entre roteiros

    # Mensagem final
    enviar_mensagem(f"✅ *{len(roteiros)} roteiros enviados!*\nBoa gravação 🎥")
    print(f"\n✓ {len(roteiros)} roteiros enviados pro Telegram.")
    return True


def enviar_ultimo_roteiro():
    """Encontra e envia o roteiro mais recente."""
    todos = sorted(BASE_DIR.glob("*/*/roteiro.txt"), key=lambda p: p.stat().st_mtime)
    if not todos:
        print("Nenhum roteiro encontrado.")
        return False

    ultimo = todos[-1]
    print(f"Enviando último roteiro: {ultimo.parent.parent.name}/{ultimo.parent.name}")
    enviar_roteiro(ultimo)
    print("✓ Enviado.")
    return True


# =============================================================================
# CLI
# =============================================================================

def main():
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg == "--ultimo":
            enviar_ultimo_roteiro()
        else:
            enviar_roteiros_do_dia(arg)
    else:
        enviar_roteiros_do_dia()


if __name__ == "__main__":
    main()
