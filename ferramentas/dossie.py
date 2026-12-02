"""Dossiê do dia — coleta SEM Claude (logo, sem chave de API).

Produz dossie.json EM CLARO (só manchete pública + links + sinais, sem ecossistema nem segredo)
para a tarefa das 8h montar a ronda e o em alta na conta do Claude. Aqui só junta a notícia e os
sinais; o texto é o Claude que escreve depois. O resultado (a ronda) é que fica protegido, no artefato.

Conteúdo do pacote:
- correr : dossiê + mapa dos itens de HOJE (para o "correr atrás").
- balanco: por dia-alvo (ontem, ou sex+sáb+dom na segunda), dossiê + mapa (para o "balanço").
- emalta : assuntos em alta com os SINAIS (busca/imprensa/UOL/manchetes), sem título/por quê/correr atrás.

Uso: CENTRAL_SENHA=... python ferramentas/dossie.py
"""
import json
import os

import editor
import emalta
from tendencias import BRT, agora

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def dossie_de(itens_dia):
    texto, mapa = editor.dossie(itens_dia)
    return {"dossie": texto, "mapa": mapa}


def main():
    hoje = agora().astimezone(BRT).date().isoformat()
    dias_balanco = editor.datas_alvo()
    alvos = sorted(set(dias_balanco) | {hoje})
    itens, falhas = editor.coletar_largo(alvos)

    correr = dossie_de([i for i in itens if i["data"] == hoje])
    balanco = []
    for d in dias_balanco:
        itens_d = [i for i in itens if i["data"] == d]
        if itens_d:
            balanco.append({"data": d, **dossie_de(itens_d)})

    # em alta: só os sinais (determinístico); o Claude escreve título/por quê/correr atrás na rodada das 8h
    try:
        assuntos, fontes = emalta.montar(escrever=False)
    except Exception as e:
        assuntos, fontes = [], [f"em alta: {str(e)[:60]}"]

    pacote = {
        "geradoEm": agora().astimezone(BRT).isoformat(timespec="minutes"),
        "hoje": hoje,
        "diasBalanco": dias_balanco,
        "correr": correr,
        "balanco": balanco,
        "emalta": {"assuntos": assuntos, "fontesForaDoAlcance": sorted(set(fontes))},
        "falhas": falhas[:8],
    }
    # Em claro de propósito: só manchete pública + links + sinais (sem ecossistema, sem segredo),
    # para a tarefa das 8h ler sem precisar de senha. O resultado (a ronda) é que fica protegido, no artefato.
    json.dump(pacote, open(os.path.join(RAIZ, "dossie.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"dossie.json gravado | hoje {hoje} | correr {len(correr['mapa'])} refs | "
          f"balanço {[b['data'] for b in balanco]} | em alta {len(assuntos)} assuntos | falhas {len(falhas)}")


if __name__ == "__main__":
    main()
