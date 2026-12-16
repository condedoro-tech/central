"""Garante que o dossie.json é de HOJE (BRT) E da MANHÃ antes da tarefa das 8h gerar.

Evita dois problemas:
- o agendamento do GitHub pode atrasar e deixar o dossiê de ontem;
- o dossiê pode ter sido montado de madrugada (ex.: 1h), quando quase não há notícia
  datada do próprio dia — aí a ronda vem rala e o mercado vem vazio.

Fluxo: atualiza o repo; se o dossiê já é de hoje E foi gerado a partir das 6h BRT, termina.
Senão, espera a coleta do GitHub chegar (git pull em intervalos); se não chegar fresca,
coleta localmente (a sessão das ~7h52 roda com notícia da manhã disponível). Se nada der,
sai com ERRO — e a tarefa NÃO deve gravar (melhor não atualizar do que gravar dado velho/ralo).

(A sessão disparada não tem auth do GitHub, então aqui NÃO se dispara workflow; só se espera/pull.)

Uso: python ferramentas/garante_dossie.py
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Hora mínima (BRT) de geração aceitável: o cron do GitHub é 6h. Dossiê de antes disso
# (ex.: 1h) é cedo demais — há pouca notícia do próprio dia — e deve ser regerado.
HORA_MIN = 6


def brt_hoje():
    return (datetime.utcnow() - timedelta(hours=3)).date().isoformat()


def _doss():
    try:
        return json.load(open(os.path.join(RAIZ, "dossie.json"), encoding="utf-8"))
    except Exception:
        return None


def _gerado_hora(d):
    """Hora (0-23, no fuso gravado = BRT) do campo geradoEm, ou None se não der para ler."""
    try:
        return datetime.fromisoformat(d.get("geradoEm")).hour
    except Exception:
        return None


def esta_fresco(alvo):
    """True se o dossiê é de hoje E foi gerado a partir de HORA_MIN (manhã)."""
    d = _doss()
    if not d or d.get("hoje") != alvo:
        return False
    h = _gerado_hora(d)
    return h is not None and h >= HORA_MIN


def pull():
    subprocess.run(["git", "-C", RAIZ, "pull", "--rebase", "--quiet"], check=False)


def main():
    alvo = brt_hoje()
    pull()
    if esta_fresco(alvo):
        print("dossiê de hoje e da manhã:", alvo)
        return
    print("dossiê ausente, de ontem ou cedo demais; aguardando a coleta do GitHub chegar...")
    for _ in range(6):             # ~6 min de espera por um dossiê fresco do GitHub
        time.sleep(60)
        pull()
        if esta_fresco(alvo):
            print("dossiê fresco chegou:", alvo)
            return
    print("não chegou fresco a tempo; coletando localmente (notícia da manhã já existe)...")
    r = subprocess.run([sys.executable, "dossie.py"], cwd=os.path.join(RAIZ, "ferramentas"))
    if r.returncode == 0 and esta_fresco(alvo):
        print("dossiê de hoje gerado localmente:", alvo)
        return
    # Se a coleta local rodou e é de hoje mas (por algum motivo) a hora não bateu, ainda assim
    # é material da manhã recém-coletado: aceita se for de hoje.
    d = _doss()
    if r.returncode == 0 and d and d.get("hoje") == alvo:
        print("dossiê de hoje gerado localmente (sem checar hora):", alvo)
        return
    sys.exit("ERRO: não obtive um dossiê de hoje. NÃO grave o radar (evita dado velho/ralo).")


if __name__ == "__main__":
    main()
