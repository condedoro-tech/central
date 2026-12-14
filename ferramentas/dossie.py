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
import concurrent.futures as cf
import json
import os

import editor
import emalta
from tendencias import BRT, agora

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Mercado da bola — consultas por assunto (veículo vem do <source>).
MERCADO_NAC = [
    '"mercado da bola" futebol brasileiro',
    'transferência OR contratação OR reforço Brasileirão',
    '"negocia" OR "acerto" OR "interesse" jogador clube Série A',
    '"pedido de dispensa" OR "renovação" OR "proposta" futebol brasileiro',
]
MERCADO_INT = [
    'brasileiro transferência OR mercado Europa futebol',
    'brasileiro "Premier League" OR "La Liga" OR "Bundesliga" OR "Serie A" mercado da bola',
    '"Real Madrid" OR "Barcelona" OR "PSG" OR "Manchester City" OR "Manchester United" OR "Bayern" OR "Liverpool" transferência',
    'Mbappé OR Haaland OR "Vinícius Júnior" OR Rodrygo OR Endrick OR Neymar mercado da bola',
]


def dossie_de(itens_dia):
    texto, mapa = editor.dossie(itens_dia)
    return {"dossie": texto, "mapa": mapa}


def _coletar_temas(consultas):
    itens = []
    with cf.ThreadPoolExecutor(editor.COLETA_PAR) as ex:
        for fut in cf.as_completed([ex.submit(editor.busca_tema, q, None, None, 1) for q in consultas]):
            try:
                itens.extend(fut.result() or [])
            except Exception:
                pass
    return itens


def mercado(hoje):
    """Dossiê do mercado da bola, em dois blocos (nacional e internacional), com refs próprias (m1, m2...)."""
    nac = [i for i in _coletar_temas(MERCADO_NAC) if i.get("data") == hoje]
    inte = [i for i in _coletar_temas(MERCADO_INT) if i.get("data") == hoje]
    linhas, mapa, por_url = [], {}, {}

    def ref(u):
        if not u:
            return "-"
        if u not in por_url:
            r = "m" + str(len(por_url) + 1)
            por_url[u] = r
            mapa[r] = u
        return por_url[u]

    def bloco(titulo, itens):
        linhas.append(f"### {titulo} ###")
        vistos = set()
        for i in itens[:60]:
            k = editor.norm(i["titulo"])
            if k in vistos:
                continue
            vistos.add(k)
            linhas.append(f"[{i['veiculo']} {i['data']}] {i['titulo']} | {ref(i.get('url'))}")

    bloco("MERCADO NACIONAL", nac)
    bloco("MERCADO INTERNACIONAL (brasileiros no exterior + grandes nomes)", inte)
    return {"dossie": "\n".join(linhas), "mapa": mapa, "n_nac": len(nac), "n_int": len(inte)}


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

    try:
        merc = mercado(hoje)
    except Exception as e:
        merc = {"dossie": "", "mapa": {}, "n_nac": 0, "n_int": 0, "erro": str(e)[:60]}

    pacote = {
        "geradoEm": agora().astimezone(BRT).isoformat(timespec="minutes"),
        "hoje": hoje,
        "diasBalanco": dias_balanco,
        "correr": correr,
        "balanco": balanco,
        "emalta": {"assuntos": assuntos, "fontesForaDoAlcance": sorted(set(fontes))},
        "mercado": {"dossie": merc["dossie"], "mapa": merc["mapa"]},
        "falhas": falhas[:8],
    }
    # Em claro de propósito: só manchete pública + links + sinais (sem ecossistema, sem segredo),
    # para a tarefa das 8h ler sem precisar de senha. O resultado (a ronda) é que fica protegido, no artefato.
    json.dump(pacote, open(os.path.join(RAIZ, "dossie.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print(f"dossie.json gravado | hoje {hoje} | correr {len(correr['mapa'])} refs | "
          f"balanço {[b['data'] for b in balanco]} | em alta {len(assuntos)} assuntos | "
          f"mercado {merc['n_nac']} nac + {merc['n_int']} int | falhas {len(falhas)}")


if __name__ == "__main__":
    main()
