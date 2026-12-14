"""Expande a ronda/balanço/em alta gerados (com códigos ref) para o formato final do artefato.

A tarefa das 8h: lê dossie.json, escreve três rascunhos com códigos (ex.: r42) e roda este script,
que troca ref→URL (pelo mapa do dossiê), limpa códigos vazados, ajusta o schema do em alta e grava
os finais prontos para o ArtifactData gravar no banco do artefato.

Uso: python expandir_8h.py <ronda_raw.json> <balanco_raw.json> <emalta_raw.json> <mercado_raw.json> <outdir>
Rascunhos:
  ronda_raw   = {"modelo","placar","clubes":[...],"outros":[...]}  (itens citam "ref"/"uolRef")
  balanco_raw = {"modelo","dias":[{"data","placar","assuntos":[{...,"veredito","uolRef","concorrentes":[{"veiculo","ref"}]}]}]}
  emalta_raw  = {"modelo","drop":[i,...],"cards":[{"i","titulo","por_que","correr_atras":[...]}]}
  mercado_raw = {"modelo","nacional":[...],"internacional":[...]}  (itens citam códigos "m.." em "ref"/"uolRef")
"""
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REF = re.compile(r"\s*\(?\b[rm]\d+\b\)?")


def scrub(s):
    if not isinstance(s, str):
        return s
    return re.sub(r"\s{2,}", " ", _REF.sub("", s)).replace(" ,", ",").replace(" .", ".").strip()


def ok_url(u):
    return isinstance(u, str) and u.startswith("https://")


def fix_item(it, mapa):
    for key in ("concorrencia", "concorrentes"):
        if key in it:
            out = []
            for c in it.get(key) or []:
                u = mapa.get(str(c.get("ref", "")).strip(), "")
                if ok_url(u):
                    c["url"] = u
                    c.pop("ref", None)
                    if "oque" in c:
                        c["oque"] = scrub(c["oque"])
                    out.append(c)
            it[key] = out
    if "uolRef" in it:
        u = mapa.get(str(it.get("uolRef", "")).strip(), "")
        it["uolUrl"] = u if (it.get("uolDeu") and ok_url(u)) else ""
        if not ok_url(u):
            it["uolDeu"] = False
        it.pop("uolRef", None)
    for k in ("titulo", "resumo", "porque", "comentario", "jogador", "clubes", "situacao"):
        if isinstance(it.get(k), str):
            it[k] = scrub(it[k])
    for k in ("apurar", "titulos", "formatos"):
        if isinstance(it.get(k), list):
            it[k] = [scrub(x) for x in it[k]]
    return it


def main():
    ronda_raw, balanco_raw, emalta_raw, mercado_raw, outdir = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
    doss = json.load(open(os.path.join(RAIZ, "dossie.json"), encoding="utf-8"))
    geradoEm = doss.get("geradoEm", "")
    correr_mapa = doss["correr"]["mapa"]
    bal_mapas = {b["data"]: b["mapa"] for b in doss["balanco"]}
    em_assuntos = doss["emalta"]["assuntos"]
    merc_mapa = (doss.get("mercado") or {}).get("mapa", {})
    os.makedirs(outdir, exist_ok=True)

    # ronda (correr atrás)
    r = json.load(open(ronda_raw, encoding="utf-8"))
    r["geradoEm"] = geradoEm
    r["clubes"] = [fix_item(c, correr_mapa) for c in r.get("clubes", [])]
    r["outros"] = [fix_item(o, correr_mapa) for o in r.get("outros", [])]
    json.dump(r, open(os.path.join(outdir, "dia_ronda.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # balanço
    b = json.load(open(balanco_raw, encoding="utf-8"))
    b["geradoEm"] = geradoEm
    for dia in b.get("dias", []):
        mapa = bal_mapas.get(dia.get("data"), {})
        dia["assuntos"] = [fix_item(a, mapa) for a in dia.get("assuntos", [])]
    json.dump(b, open(os.path.join(outdir, "dia_balanco.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # em alta: junta o texto gerado aos sinais do dossiê e ajusta o schema do artefato
    em = json.load(open(emalta_raw, encoding="utf-8"))
    cards = {c["i"]: c for c in em.get("cards", [])}
    drop = set(em.get("drop", []))
    assuntos = []
    for i, a in enumerate(em_assuntos):
        if i in drop or i not in cards:
            continue
        c = cards[i]
        im = a["sinais"]["imprensa"]
        assuntos.append({
            "entidade": a["entidade"], "origem": a.get("origem", "lista"), "temperatura": a["temperatura"],
            "uol": {"status": a["uol"]["status"], "link": (a["uol"].get("links") or [""])[0]},
            "sinais": {"busca": a["sinais"]["busca"],
                       "imprensa": {"veiculos": im.get("veiculos_distintos", 0), "horas": im.get("janela_horas", 0)}},
            "manchetes": [{"veiculo": m["veiculo"], "titulo": m["titulo"], "url": m["url"]} for m in a.get("manchetes", [])[:5]],
            "titulo": scrub(c.get("titulo")), "por_que": scrub(c.get("por_que")),
            "correr_atras": [scrub(x) for x in c.get("correr_atras", [])],
        })
    json.dump({"geradoEm": geradoEm, "modelo": em.get("modelo", ""), "assuntos": assuntos},
              open(os.path.join(outdir, "dia_emalta.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # dossiê para os BOTÕES PESSOAIS: texto do correr + sinais do em alta (schema do artefato, sem o texto),
    # e o mapa de links num doc à parte (o conjunto não cabe num doc só de 256 KB).
    em_pagina = []
    for a in em_assuntos:
        im = a["sinais"]["imprensa"]
        em_pagina.append({
            "entidade": a["entidade"], "origem": a.get("origem", "lista"), "temperatura": a["temperatura"],
            "uol": {"status": a["uol"]["status"], "link": (a["uol"].get("links") or [""])[0]},
            "sinais": {"busca": a["sinais"]["busca"],
                       "imprensa": {"veiculos": im.get("veiculos_distintos", 0), "horas": im.get("janela_horas", 0)}},
            "manchetes": [{"veiculo": m["veiculo"], "titulo": m["titulo"], "url": m["url"]} for m in a.get("manchetes", [])[:5]],
        })
    json.dump({"dossie": doss["correr"]["dossie"], "emalta": em_pagina},
              open(os.path.join(outdir, "dia_dossie.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({"mapa": correr_mapa}, open(os.path.join(outdir, "dia_dossie_mapa.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # mercado da bola (nacional + internacional)
    mk = json.load(open(mercado_raw, encoding="utf-8"))
    mk["geradoEm"] = geradoEm
    mk["nacional"] = [fix_item(x, merc_mapa) for x in mk.get("nacional", [])]
    mk["internacional"] = [fix_item(x, merc_mapa) for x in mk.get("internacional", [])]
    json.dump(mk, open(os.path.join(outdir, "dia_mercado.json"), "w", encoding="utf-8"), ensure_ascii=False)

    print(f"ok | ronda {len(r['clubes'])} clubes + {len(r['outros'])} outros | "
          f"balanço {sum(len(d['assuntos']) for d in b.get('dias', []))} assuntos | em alta {len(assuntos)} assuntos | "
          f"mercado {len(mk['nacional'])} nac + {len(mk['internacional'])} int | dossiê pessoal {len(doss['correr']['mapa'])} refs")


if __name__ == "__main__":
    main()
