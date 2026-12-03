"""Garante que o dossie.json é de HOJE (BRT) antes da tarefa das 8h gerar.

Evita a corrida de horário: o agendamento do GitHub pode atrasar e deixar o dossiê velho.
Fluxo: atualiza o repo; se o dossiê já é de hoje, termina. Senão, espera a coleta do GitHub
chegar (git pull em intervalos). Se não chegar, tenta coletar localmente. Se nada der, sai com
ERRO — e a tarefa NÃO deve gravar (melhor não atualizar do que gravar dado velho).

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


def brt_hoje():
    return (datetime.utcnow() - timedelta(hours=3)).date().isoformat()


def hoje_do_dossie():
    try:
        return json.load(open(os.path.join(RAIZ, "dossie.json"), encoding="utf-8")).get("hoje")
    except Exception:
        return None


def pull():
    subprocess.run(["git", "-C", RAIZ, "pull", "--rebase", "--quiet"], check=False)


def main():
    alvo = brt_hoje()
    pull()
    if hoje_do_dossie() == alvo:
        print("dossiê já é de hoje:", alvo)
        return
    print("dossiê ainda não é de hoje; aguardando a coleta do GitHub chegar...")
    for _ in range(14):            # ~14 min de espera
        time.sleep(60)
        pull()
        if hoje_do_dossie() == alvo:
            print("dossiê de hoje chegou:", alvo)
            return
    print("não chegou a tempo; tentando coleta local...")
    r = subprocess.run([sys.executable, "dossie.py"], cwd=os.path.join(RAIZ, "ferramentas"))
    if r.returncode == 0 and hoje_do_dossie() == alvo:
        print("dossiê de hoje gerado localmente:", alvo)
        return
    sys.exit("ERRO: não obtive um dossiê de hoje. NÃO grave o radar (evita dado velho).")


if __name__ == "__main__":
    main()
