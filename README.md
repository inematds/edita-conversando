# Editar conversando

[![Editar conversando](guia/assets/banner.jpg)](https://inematds.github.io/edita-conversando/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## O que é

Um kit gratuito para editar a sua gravação conversando com a IA, sem perder o controle. Serve para quem grava falando
para a câmera (criador, professor, pequeno negócio) e perde horas cortando pausa e frase repetida. A IA mostra um plano
com o tempo de cada corte, você aprova item por item, recebe o rascunho com legenda, pede uma correção pontual e abre o
projeto no seu editor. Precisa de um computador e do Codex ou do Claude Code; o vídeo não sai da sua máquina.

Você grava, fala com pausas e repete frase, e a edição come a sua noite. Agora dá para **pedir a edição em português**:
o agente te mostra um **plano com tempo antes de cortar**, você aprova, recebe o rascunho com legenda, pede **uma
correção pontual** e abre o **projeto editável** para o ajuste final. É o método do plugin oficial do CapCut para o
Codex, e este kit faz o mesmo **de graça, no seu computador**, com qualquer agente (Codex, Claude Code) ou à mão.

## 📖 Guia de uso

Guia completo (landing + passo a passo): **https://inematds.github.io/edita-conversando/guia/**

## O método em 5 passos

| passo | você | o agente / o kit |
|---|---|---|
| 1. Pedido | diz o que MANTER, o que TIRAR e o que PRESERVAR | transcreve com tempo por palavra |
| 2. Plano | lê o plano com tempo | `editar.py plano` → `plano.md` (pausas, muletas, frases repetidas, com motivo) — **nada cortado** |
| 3. Aprovação | aprova, recusa o que estiver errado | `editar.py aprovar --recusar 5,9` → `aplicar` → rascunho + legenda com destaque |
| 4. Revisão pontual | pede UMA mudança | `editar.py revisar --restaurar-depois "trecho"` → só aquele item volta |
| 5. Projeto editável | abre no editor e ajusta à mão | `editar.py exportar` → `projeto.mlt` (Shotcut/Kdenlive) + `projeto.edl` (DaVinci/Premiere) + `.srt` |

Prompts prontos de cada passo: [`prompts/PROMPTS.md`](prompts/PROMPTS.md).

## Comece colando isto no seu agente (aberto na pasta do vídeo)

```text
Leia o repositório https://github.com/inematds/edita-conversando (README, prompts/PROMPTS.md e ferramentas/editar.py).
Copie ferramentas/editar.py para esta pasta. Transcreva o meu vídeo com tempo por palavra (Whisper local, saída JSON com segments[].words),
rode o passo "plano" e me mostre o plano.md. NÃO corte nada até eu aprovar.
```

## A simulação real (27/11/2026)

Gravação de câmera de 2:12, sem roteiro, falando de um alerta de tornado:

| etapa | resultado |
|---|---|
| plano proposto | 21 mudanças: 16 pausas (0,6 a 2,9 s) e 5 "muletas" |
| aprovação | as 5 "muletas" eram o artigo **"um"** ("um tornado", "um alerta") → **recusadas** |
| rascunho v1 | **2:12,5 → 1:55,4** (−17,1 s), legenda com destaque, 8 s de processamento |
| revisão pontual | "devolve a pausa depois de *eu levanto essa questão*" → só esse item voltou → 1:57,7 |
| projeto editável | 15 trechos em `projeto.mlt` e `projeto.edl`, legenda `.srt` |

Se o corte fosse automático, sem plano, o vídeo teria perdido cinco "um" no meio das frases. **É por isso que o plano
vem antes do corte.** O kit foi corrigido depois disso: na 0.1.1 "um" só conta como muleta em inglês, e na 0.1.2 um item recusado fica protegido de qualquer outro corte (na 1ª rodada, uma pausa aprovada que caía dentro do "um" levou a palavra junto; os números acima são da rodada corrigida). Tudo em
[`exemplos/simulacao/`](exemplos/simulacao/).

## Instalação técnica

### Precisa de

- `ffmpeg` e Python 3 (sem bibliotecas extras);
- uma transcrição com tempo por palavra (`words.json` ou o JSON do Whisper com `segments[].words`).

### Testes

`python3 -m unittest discover -s tests` → 15 testes (item recusado protegido de outro corte, plano, aprovação, recusa, revisão que muda um item só, legenda que
acompanha o corte, destaque, projeto MLT/EDL e um vídeo de verdade gerado e cortado pelo ffmpeg).

### Comandos

```bash
python3 ferramentas/editar.py plano     words.json --video bruto.mp4 [--lingua pt|es|en]
python3 ferramentas/editar.py aprovar   plano.json [--recusar 5,9]
python3 ferramentas/editar.py aplicar   plano.json --destacar "termo 1,termo 2"
python3 ferramentas/editar.py revisar   plano.json --restaurar-depois "trecho da fala"   # ou --restaurar N
python3 ferramentas/editar.py exportar  plano.json [--fps 30]
```

Transcrição com tempo por palavra (exemplo com Whisper): `whisper bruto.mp4 --language pt --word_timestamps True --output_format json`.

## O processo, do início ao fim

1. 🧠 Você: o pedido (manter, tirar, preservar) — `prompts/PROMPTS.md` §1.
2. ⚙️ Transcrição com tempo por palavra → `words.json`.
3. ⚙️ `editar.py plano` → `plano.md` (nada cortado).
4. 🧠 Você: `editar.py aprovar [--recusar …]`.
5. ⚙️ `editar.py aplicar` → `rascunho-v1.mp4` + `.srt` + `.ass`.
6. 🧠 Você: correção pontual → `editar.py revisar` → `aplicar` de novo.
7. ⚙️ `editar.py exportar` → `projeto.mlt` + `projeto.edl`.

## Limites

Ver [`LIMITES.md`](LIMITES.md): o plugin do CapCut não foi testado aqui; a abertura do `.mlt`/`.edl` nos editores
não foi testada nesta máquina; o detector de frase repetida só olha frases vizinhas (repetição dentro da mesma frase passa); o projeto .mlt/.edl é para editor de computador, não abre no CapCut.

Licença MIT · conteúdo aberto e gratuito do **[inema.club](https://inema.club)**.
