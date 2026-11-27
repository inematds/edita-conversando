# Edit by talking

[![Edit by talking](guia/assets/banner-en.jpg)](https://inematds.github.io/edita-conversando/guia/en/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## What it is

A free kit for editing your recording by talking with the AI, without losing control. It is for people who record
themselves talking to the camera (creators, teachers, small businesses) and lose hours cutting pauses and repeated
sentences. The AI shows a plan with the time of each cut, you approve it item by item, get the draft with captions, ask
for one targeted fix and open the project in your editor. You need a computer and Codex or Claude Code; the video never
leaves your machine.

You record, you speak with pauses and repeat sentences, and editing eats up your night. Now you can **ask for the edit
in plain language**: the agent shows you a **timed plan before cutting**, you approve it, get the draft with captions,
ask for **one targeted fix** and open the **editable project** for the final adjustments. This is the method of the
official CapCut plugin for Codex, and this kit does the same **for free, on your computer**, with any agent (Codex,
Claude Code) or by hand.

## 📖 User guide

Full guide (landing page + step by step): **https://inematds.github.io/edita-conversando/guia/en/**

## The method in 5 steps

| step | you | the agent / the kit |
|---|---|---|
| 1. Request | say what to KEEP, what to REMOVE and what to PRESERVE | transcribes with word-level timestamps |
| 2. Plan | read the timed plan | `editar.py plano` → `plano.md` (pauses, filler words, repeated sentences, with the reason) — **nothing cut** |
| 3. Approval | approve, reject whatever is wrong | `editar.py aprovar --recusar 5,9` → `aplicar` → draft + captions with highlights |
| 4. Targeted revision | ask for ONE change | `editar.py revisar --restaurar-depois "trecho"` → only that item comes back |
| 5. Editable project | open it in the editor and adjust by hand | `editar.py exportar` → `projeto.mlt` (Shotcut/Kdenlive) + `projeto.edl` (DaVinci/Premiere) + `.srt` |

Ready-made prompts for each step: [`prompts/PROMPTS.md`](prompts/PROMPTS.md) (in Portuguese).

## Start by pasting this into your agent (opened in the video folder)

```text
Read the repository https://github.com/inematds/edita-conversando (README, prompts/PROMPTS.md and ferramentas/editar.py).
Copy ferramentas/editar.py into this folder. Transcribe my video with word-level timestamps (local Whisper, JSON output with segments[].words, --lingua en for English),
run the "plano" step and show me plano.md. Do NOT cut anything until I approve.
```

## The real simulation (27/11/2026)

A 2:12 camera recording in Portuguese, unscripted, talking about a tornado warning:

| stage | result |
|---|---|
| proposed plan | 21 changes: 16 pauses (0.6 to 2.9 s) and 5 "filler words" |
| approval | the 5 "filler words" were **"um"**, which in Portuguese is the article "a" ("um tornado", "um alerta") → **rejected** |
| draft v1 | **2:12.5 → 1:55.4** (−17.1 s), captions with highlights, 8 s of processing |
| targeted revision | "devolve a pausa depois de *eu levanto essa questão*" (put back the pause after that phrase) → only that item came back → 1:57.7 |
| editable project | 15 segments in `projeto.mlt` and `projeto.edl`, `.srt` captions |

Had the cut been automatic, with no plan, the video would have lost five instances of "um" in the middle of sentences.
**That is why the plan comes before the cut.** The kit was fixed after this (v0.1.1: "um" only counts as a filler word
in English; v0.1.2: a rejected item is protected from any other cut — in the first run an approved pause inside the "um" took the word with it; the numbers are from the corrected run). Everything is in [`exemplos/simulacao/`](exemplos/simulacao/) (in Portuguese).

## Technical installation

### Requirements

- `ffmpeg` and Python 3 (no extra libraries);
- a transcript with word-level timestamps (`words.json` or the Whisper JSON with `segments[].words`).

### Tests

`python3 -m unittest discover -s tests` → 15 tests (rejected item protected from other cuts, plan, approval, rejection, revision that changes only one item,
captions that follow the cut, highlighting, MLT/EDL project and a real video generated and cut by ffmpeg).

### Commands

```bash
python3 ferramentas/editar.py plano     words.json --video bruto.mp4 [--lingua pt|es|en]
python3 ferramentas/editar.py aprovar   plano.json [--recusar 5,9]
python3 ferramentas/editar.py aplicar   plano.json --destacar "termo 1,termo 2"
python3 ferramentas/editar.py revisar   plano.json --restaurar-depois "trecho da fala"   # ou --restaurar N
python3 ferramentas/editar.py exportar  plano.json [--fps 30]
```

Transcript with word-level timestamps (example with Whisper): `whisper bruto.mp4 --language pt --word_timestamps True --output_format json`.

## The process, from start to finish

1. 🧠 You: the request (keep, remove, preserve) — `prompts/PROMPTS.md` §1.
2. ⚙️ Transcription with word-level timestamps → `words.json`.
3. ⚙️ `editar.py plano` → `plano.md` (nothing cut).
4. 🧠 You: `editar.py aprovar [--recusar …]`.
5. ⚙️ `editar.py aplicar` → `rascunho-v1.mp4` + `.srt` + `.ass`.
6. 🧠 You: targeted fix → `editar.py revisar` → `aplicar` again.
7. ⚙️ `editar.py exportar` → `projeto.mlt` + `projeto.edl`.

## Limitations

See [`LIMITES.md`](LIMITES.md) (in Portuguese): the CapCut plugin was not tested here; opening the `.mlt`/`.edl` files
in the editors was not tested on this machine; the repeated-sentence detector only looks at neighboring sentences
(repetition within the same sentence gets through); the .mlt/.edl project is for desktop editors and does not open in
CapCut.

MIT License · open and free content from **[inema.club](https://inema.club)**.
