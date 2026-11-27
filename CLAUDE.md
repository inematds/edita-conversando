# CLAUDE.md — edita-conversando

Kit "editar conversando": plano com tempo antes do corte → aprovação → rascunho com legenda → revisão pontual →
projeto editável. Ferramenta única: `ferramentas/editar.py` (só ffmpeg + Python 3). Prompts em `prompts/PROMPTS.md`.

- Nunca cortar sem o plano aprovado (`aplicar` recusa com código 2).
- Revisão muda só o item pedido; o resto do plano fica igual.
- Commits: autor `inematds <inematds@gmail.com>`. Nada de MP4 no repo.
- Testes: `python3 -m unittest discover -s tests`.

## O processo, do início ao fim

1. 🧠 Pedido: o que manter, tirar e preservar (`prompts/PROMPTS.md` §1).
2. ⚙️ Transcrição com tempo por palavra (Whisper local) → `words.json`.
3. ⚙️ `editar.py plano words.json --video bruto.mp4` → `plano.md`.
4. 🧠 Aprovação: `editar.py aprovar plano.json [--recusar N,M]`.
5. ⚙️ `editar.py aplicar plano.json --destacar "termos"` → `rascunho-v1.mp4` + `.srt` + `.ass`.
6. 🧠 Revisão pontual: `editar.py revisar plano.json --restaurar-depois "trecho"` → `aplicar` de novo.
7. ⚙️ `editar.py exportar plano.json` → `projeto.mlt` + `projeto.edl`.

## Self-learning

When I correct you, or you catch yourself making a mistake: before continuing, add the lesson as a one-line rule under ## Lessons, so it never happens again.

## Lessons
- "um" é artigo em português: a 1ª versão marcou "um tornado" como muleta (simulação 27/11/2026). Lista de muletas por língua.
