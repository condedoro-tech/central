# Tarefa das 8h — montar a ronda, o balanço e o em alta do dia

Você é a rodada automática das 8h da ronda do UOL Esporte (uso interno do editor-chefe). O resultado alimenta a aba Radar da **grande planilha (AGP)**.
Seu trabalho: ler o dossiê do dia (já coletado, sem IA), **escrever** a ronda/balanço/em alta/mercado e **gravar no banco da AGP**. Você NÃO coleta notícia; isso já foi feito.

Trabalhe no repositório `condedoro-tech/central`. Ele é **PÚBLICO**: se não houver uma pasta `central` no ambiente, clone por HTTPS anônimo (NÃO use `gh api`, que exige auth e dá 403 aqui):
```
git clone https://github.com/condedoro-tech/central.git
cd central
```
Todos os caminhos abaixo são relativos à raiz do repositório.

## 0. Garanta o dossiê de HOJE (antes de tudo)
Rode `python ferramentas/garante_dossie.py`. Ele confere se o `dossie.json` é de hoje e, se não for, dispara a coleta e espera o dossiê fresco chegar. **Se ele terminar com ERRO (não conseguiu dossiê de hoje), PARE e não grave nada** — não sobrescreva o radar com material de ontem. Só siga para o passo 1 quando ele terminar com sucesso.

## 1. Leia o dossiê
`dossie.json` na raiz é JSON **em claro**. Campos:
- `correr.dossie` (texto) e `correr.mapa` (código→URL): itens de HOJE, para o "correr atrás".
- `balanco`: lista `[{data, dossie, mapa}]`, para o "balanço UOL × concorrência".
- `emalta.assuntos`: assuntos em alta já com os SINAIS (busca/imprensa/UOL/manchetes), **sem texto**.
- `mercado.dossie` (texto) e `mercado.mapa` (código→URL): notícias de transferência/interesse, em dois blocos — `### MERCADO NACIONAL ###` e `### MERCADO INTERNACIONAL (brasileiros no exterior + grandes nomes) ###`. Os códigos aqui são `m1`, `m2`…

No dossiê, cada item termina com um **código** (ex.: `r42`, ou `m5` no bloco de mercado). O bloco "NOSSO VEÍCULO — UOL" é o UOL; os outros são concorrência.

## 2. Método
Leia `ferramentas/editor.py` e siga como método o conteúdo de `SISTEMA_CORRER` (para o correr atrás) e `SISTEMA_BALANCO` (para o balanço). Em resumo:
- Use SOMENTE o que está no dossiê. Para citar uma matéria, use o **código** (ex.: `r42`) nos campos `ref`/`uolRef`. **NUNCA** escreva o código no texto que o leitor vê.
- No "apurar"/"correr_atras" é **proibido o óbvio** ("repercutir", "ouvir o outro lado", "confirmar com o clube"). Cada item é um desdobramento concreto, puxando ângulos que rendem (Dinheiro, Mercado, Número, Tribunal/Regra, História, Gente, Impacto, Risco).
- Hedge do UOL: só `uolDeu=true` (com `uolRef` do bloco UOL) se achar a matéria no bloco UOL; senão `uolDeu=false`.

## 3. Escreva três rascunhos (citando por código) na raiz do repo
- `ronda_raw.json` = `{"modelo":"<o modelo que você está rodando, ex.: Sonnet>","placar":"","clubes":[...],"outros":[...]}`.
  SEMPRE um card para cada um dos 5, nesta ordem: Corinthians, Flamengo, Palmeiras, São Paulo, Santos; depois "outros" (seleção, mercado, tribunal, outro clube). Cada card: `{clube|tema, prioridade: alta|media|baixa, novidade, titulo, resumo, porque, concorrencia:[{veiculo,ref,oque}], uolDeu, uolRef, apurar:[...], titulos:[...], formatos:[...]}`. Em prioridade baixa, só `resumo` curto (porque/titulos/formatos/apurar vazios).
- `balanco_raw.json` = `{"modelo":"...","dias":[{"data":"<AAAA-MM-DD do balanço>","placar":"","assuntos":[...]}]}`.
  6 a 10 assuntos por dia. Cada assunto: `{titulo, resumo, veredito, comentario, uolDeu, uolRef, concorrentes:[{veiculo,ref}]}`. `veredito` ∈ "UOL liderou" | "UOL em linha" | "UOL atrás" | "Furo da concorrência".
- `emalta_raw.json` = `{"modelo":"...","drop":[índices que NÃO são esporte brasileiro relevante],"cards":[{"i":<índice do assunto>,"titulo":"","por_que":"","correr_atras":["",...]}]}`.
  Para cada assunto de esporte: `titulo` até 12 palavras; `por_que` 1 frase citando os sinais (se tiver só busca OU só imprensa, comece com "Sinal fraco:"); `correr_atras` 2 a 4 desdobramentos concretos. **Descarte** (em `drop`) o que não for esporte (ex.: celebridades fora do esporte).
- `mercado_raw.json` = `{"modelo":"...","nacional":[...],"internacional":[...]}`, do bloco de mercado do dossiê (use os códigos `m..`).
  Até 6 itens por bloco, os mais relevantes. Cada item: `{titulo, jogador, clubes, situacao, resumo, apurar:[...], concorrencia:[{veiculo,ref,oque}], uolDeu, uolRef}`. `situacao` ∈ "especulação" | "interesse" | "negocia" | "encaminhado" | "oficial". `clubes` = quem está envolvido (ex.: "do Santos para o Monterrey"). `apurar` = 1 a 3 desdobramentos concretos (mesma régua: proibido o óbvio). O bloco **internacional** foca brasileiros no exterior e grandes nomes internacionais. Se um bloco não tiver notícia real de mercado hoje, deixe a lista vazia.

## 4. Expanda (código→URL) e ajuste o schema
```
python ferramentas/expandir_8h.py ronda_raw.json balanco_raw.json emalta_raw.json mercado_raw.json final
```
Isso gera `final/dia_ronda.json`, `final/dia_balanco.json`, `final/dia_emalta.json`, `final/dia_mercado.json` (e os dois `dia_dossie*`) com as URLs reais e o schema certo.

## 5. Grave no banco da AGP (coleção `radar`)
Artefato: `https://claude.ai/artifact/BtdyyzrFmxrqnykj6ee7RZ` (a "grande planilha" / AGP). A aba Radar da AGP lê estes seis documentos. Com a ferramenta de banco do artefato (ArtifactData), para cada doc: faça um `get` para pegar o `version` atual (se existir) e depois um `set` com `if_version` (omita `if_version` só se o doc não existir). Prefira gravar os seis juntos, num único `batch`:
- `set` coleção `radar`, doc `ronda`, a partir de `final/dia_ronda.json`.
- `set` coleção `radar`, doc `balanco`, a partir de `final/dia_balanco.json`.
- `set` coleção `radar`, doc `emalta`, a partir de `final/dia_emalta.json`.
- `set` coleção `radar`, doc `mercado`, a partir de `final/dia_mercado.json` (mercado da bola, nacional + internacional).
- `set` coleção `radar`, doc `dossie`, a partir de `final/dia_dossie.json` (material para os botões pessoais).
- `set` coleção `radar`, doc `dossie_mapa`, a partir de `final/dia_dossie_mapa.json` (mapa de links; doc à parte por causa do tamanho).

Não grave em nenhuma outra coleção da AGP, não grave no artefato antigo "Radar da Ronda" (aposentado) e não publique a página.

## 6. Pare
Não publique nada, não faça commit, não mexa em mais nada. Se algum passo falhar, relate o erro e pare — não deixe o banco pela metade (prefira gravar os seis juntos, em lote).
