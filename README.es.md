# Editar conversando

[![Editar conversando](guia/assets/banner-es.jpg)](https://inematds.github.io/edita-conversando/guia/es/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

## Qué es

Un kit gratuito para editar tu grabación conversando con la IA, sin perder el control. Es para quien graba hablando
a la cámara (creador, profesor, pequeño negocio) y pierde horas cortando pausas y frases repetidas. La IA muestra un plan
con el tiempo de cada corte, tú apruebas punto por punto, recibes el borrador con subtítulos, pides una corrección puntual y abres el
proyecto en tu editor. Necesitas una computadora y Codex o Claude Code; el video no sale de tu máquina.

Grabas, hablas con pausas y repites frases, y la edición se te come la noche. Ahora puedes **pedir la edición en lenguaje natural**:
el agente te muestra un **plan con tiempos antes de cortar**, tú apruebas, recibes el borrador con subtítulos, pides **una
corrección puntual** y abres el **proyecto editable** para el ajuste final. Es el método del plugin oficial de CapCut para
Codex, y este kit hace lo mismo **gratis, en tu computadora**, con cualquier agente (Codex, Claude Code) o a mano.

## 📖 Guía de uso

Guía completa (landing + paso a paso): **https://inematds.github.io/edita-conversando/guia/es/**

## El método en 5 pasos

| paso | tú | el agente / el kit |
|---|---|---|
| 1. Pedido | dices qué MANTENER, qué QUITAR y qué PRESERVAR | transcribe con tiempo por palabra |
| 2. Plan | lees el plan con tiempos | `editar.py plano` → `plano.md` (pausas, muletillas, frases repetidas, con motivo) — **nada cortado** |
| 3. Aprobación | apruebas, rechazas lo que esté mal | `editar.py aprovar --recusar 5,9` → `aplicar` → borrador + subtítulos con resaltado |
| 4. Revisión puntual | pides UN cambio | `editar.py revisar --restaurar-depois "trecho"` → solo vuelve ese elemento |
| 5. Proyecto editable | lo abres en el editor y ajustas a mano | `editar.py exportar` → `projeto.mlt` (Shotcut/Kdenlive) + `projeto.edl` (DaVinci/Premiere) + `.srt` |

Prompts listos para cada paso (en portugués): [`prompts/PROMPTS.md`](prompts/PROMPTS.md).

## Empieza pegando esto en tu agente (abierto en la carpeta del video)

```text
Lee el repositorio https://github.com/inematds/edita-conversando (README, prompts/PROMPTS.md y ferramentas/editar.py).
Copia ferramentas/editar.py en esta carpeta. Transcribe mi video con tiempo por palabra (Whisper local, salida JSON con segments[].words, --lingua es para español),
ejecuta el paso "plano" y muéstrame plano.md. NO cortes nada hasta que yo apruebe.
```

## La simulación real (27/11/2026)

Grabación de cámara de 2:12, sin guion, hablando de una alerta de tornado:

| etapa | resultado |
|---|---|
| plan propuesto | 21 cambios: 16 pausas (0,6 a 2,9 s) y 5 "muletillas" |
| aprobación | las 5 "muletillas" eran **"um"**, que en portugués es un artículo ("un"), como en "um tornado", "um alerta" → **rechazadas** |
| borrador v1 | **2:12,5 → 1:55,4** (−17,1 s), subtítulos con resaltado, 8 s de procesamiento |
| revisión puntual | "devolve a pausa depois de *eu levanto essa questão*" ("devuelve la pausa después de *yo planteo esta cuestión*") → solo volvió ese elemento → 1:57,7 |
| proyecto editable | 15 fragmentos en `projeto.mlt` y `projeto.edl`, subtítulos `.srt` |

Si el corte fuera automático, sin plan, el video habría perdido cinco "um" en medio de las frases. **Por eso el plan
viene antes del corte.** El kit se corrigió después de esto (v0.1.1: "um" solo cuenta como muletilla en inglés; v0.1.2: un elemento rechazado queda protegido de cualquier otro corte — en la 1.ª ronda una pausa aprobada dentro del "um" se llevó la palabra; los números son de la ronda corregida). Todo en
[`exemplos/simulacao/`](exemplos/simulacao/) (en portugués).

## Instalación técnica

### Necesitas

- `ffmpeg` y Python 3 (sin bibliotecas adicionales);
- una transcripción con tiempo por palabra (`words.json` o el JSON de Whisper con `segments[].words`).

### Pruebas

`python3 -m unittest discover -s tests` → 15 pruebas (elemento rechazado protegido de otros cortes, plan, aprobación, rechazo, revisión que cambia un solo elemento, subtítulos que
siguen el corte, resaltado, proyecto MLT/EDL y un video de verdad generado y cortado con ffmpeg).

### Comandos

```bash
python3 ferramentas/editar.py plano     words.json --video bruto.mp4 [--lingua pt|es|en]
python3 ferramentas/editar.py aprovar   plano.json [--recusar 5,9]
python3 ferramentas/editar.py aplicar   plano.json --destacar "termo 1,termo 2"
python3 ferramentas/editar.py revisar   plano.json --restaurar-depois "trecho da fala"   # ou --restaurar N
python3 ferramentas/editar.py exportar  plano.json [--fps 30]
```

Transcripción con tiempo por palabra (ejemplo con Whisper): `whisper bruto.mp4 --language pt --word_timestamps True --output_format json`.

## El proceso, de principio a fin

1. 🧠 Tú: el pedido (mantener, quitar, preservar) — `prompts/PROMPTS.md` §1 (en portugués).
2. ⚙️ Transcripción con tiempo por palabra → `words.json`.
3. ⚙️ `editar.py plano` → `plano.md` (nada cortado).
4. 🧠 Tú: `editar.py aprovar [--recusar …]`.
5. ⚙️ `editar.py aplicar` → `rascunho-v1.mp4` + `.srt` + `.ass`.
6. 🧠 Tú: corrección puntual → `editar.py revisar` → `aplicar` de nuevo.
7. ⚙️ `editar.py exportar` → `projeto.mlt` + `projeto.edl`.

## Límites

Ver [`LIMITES.md`](LIMITES.md) (en portugués): el plugin de CapCut no se probó aquí; la apertura del `.mlt`/`.edl` en los editores
no se probó en esta máquina; el detector de frases repetidas solo revisa frases vecinas (una repetición dentro de la misma frase pasa sin detectarse); el proyecto .mlt/.edl es para editores de computadora, no se abre en CapCut.

Licencia MIT · contenido abierto y gratuito de **[inema.club](https://inema.club)**.
