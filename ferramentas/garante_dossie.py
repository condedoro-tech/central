"""Garante que o dossie.json é de HOJE (BRT) antes da tarefa das 8h gerar.

Evita a corrida de horário: o agendamento do GitHub pode atrasar e deixar o dossiê velho.
Fluxo: atualiza o repo; se o dossiê já é de hoje, termina. Senão, dispara a coleta no GitHub
Actions (rede confiável) e espera chegar; se não der, tenta coletar localmente; se nada der,
sai com ERRO — e a tarefa NÃO deve gravar (melhor não atualizar do que gravar dado velho).

Uso: python ferramentas/garante_dossie.py [--forcar]
  --forcar: ignora o dossiê atual e força uma coleta nova (para testar o caminho completo).
"""
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "condedoro-tech/central"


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
    forcar = "--forcar" in sys.argv
    alvo = brt_hoje()
    pull()
    if not forcar and hoje_do_dossie() == alvo:
        print("dossiê já é de hoje:", alvo)
        return

    disp = subprocess.run(["gh", "api", "-X", "POST",
                           f"repos/{REPO}/actions/workflows/dossie.yml/dispatches", "-f", "ref=main"])
    if disp.returncode == 0:
        print("coleta disparada no GitHub Actions; aguardando o dossiê de hoje...")
        for _ in range(20):            # ~10 min
            time.sleep(30)
            pull()
            if hoje_do_dossie() == alvo:
                print("dossiê de hoje chegou (Actions):", alvo)
                return
        print("o Actions demorou demais; tentando coleta local...")
    else:
        print("não consegui disparar o Actions; tentando coleta local...")

    r = subprocess.run([sys.executable, "dossie.py"], cwd=os.path.join(RAIZ, "ferramentas"))
    if r.returncode == 0 and hoje_do_dossie() == alvo:
        print("dossiê de hoje gerado localmente:", alvo)
        return

    sys.exit("ERRO: não obtive um dossiê de hoje. NÃO grave o radar (evita dado velho).")


if __name__ == "__main__":
    main()
