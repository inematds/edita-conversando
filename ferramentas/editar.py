#!/usr/bin/env python3
"""Editar conversando: plano com tempo ANTES do corte, aprovação, rascunho, revisão pontual e projeto editável.

O mesmo método do plugin do CapCut para o Codex, feito com ferramentas grátis no seu computador
(ffmpeg + uma transcrição com tempo por palavra). Serve no Codex, no Claude Code ou à mão.

    python3 editar.py plano     transcricao.json --video bruto.mp4      -> plano.json + plano.md
    python3 editar.py aprovar   plano.json [--recusar 3,7]               -> marca o plano como aprovado
    python3 editar.py aplicar   plano.json [--destacar "tornado,defesa civil"] -> rascunho.mp4 + .srt + .ass
    python3 editar.py revisar   plano.json --restaurar 5 | --restaurar-depois "segunda dica"
    python3 editar.py exportar  plano.json                               -> projeto.mlt (Shotcut/Kdenlive) + projeto.edl

Nada é cortado sem o plano aprovado. A revisão muda só o item pedido; o resto do plano fica igual.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import shlex
import subprocess
import sys
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

# "um" é artigo em português ("um tornado"): só conta como muleta em inglês.
MULETAS = {"pt": {"ah", "ahn", "aham", "eh", "hum", "hmm", "uhm"},
           "es": {"ah", "eh", "em", "este", "hmm", "mmm"},
           "en": {"ah", "uh", "um", "uhm", "er", "erm", "hmm"}}
FIM_DE_FRASE = re.compile(r"[.!?…]$")


# ---------------------------------------------------------------- transcrição
@dataclass
class Palavra:
    texto: str
    ini: float
    fim: float


def ler_palavras(caminho: str | Path) -> list[Palavra]:
    """Aceita words.json (lista plana) ou o JSON do Whisper com `segments[].words[]`."""
    d = json.loads(Path(caminho).read_text(encoding="utf-8"))
    if isinstance(d, dict):
        d = d.get("segments", d.get("words", []))
    if d and isinstance(d[0], dict) and "words" in d[0]:
        d = [w for s in d for w in s.get("words", [])]
    out = []
    for w in d:
        t = str(w.get("word", w.get("text", ""))).strip()
        a = w.get("start", w.get("ini"))
        b = w.get("end", w.get("fim"))
        if t and a is not None and b is not None:
            out.append(Palavra(t, float(a), float(b)))
    if not out:
        raise SystemExit(f"{caminho}: nenhuma palavra com tempo (rode o Whisper com tempo por palavra)")
    return out


def hms(s: float) -> str:
    s = max(0.0, s)
    m, r = divmod(s, 60)
    return f"{int(m):02d}:{r:05.2f}"


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", "", t).strip()


def frases(ps: list[Palavra]) -> list[list[int]]:
    """Índices de palavras agrupados em frases (pontuação final ou pausa > 1,2 s)."""
    out, cur = [], []
    for i, p in enumerate(ps):
        if cur and p.ini - ps[cur[-1]].fim > 1.2:
            out.append(cur)
            cur = []
        cur.append(i)
        if FIM_DE_FRASE.search(p.texto):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- plano
def montar_plano(ps: list[Palavra], pausa_max: float = 0.6, respiro: float = 0.45,
                 meio: float = 0.2, similar: float = 0.78, lingua: str = "pt") -> list[dict]:
    """Lista de mudanças propostas, cada uma com tempo, motivo e status `proposto`."""
    itens: list[dict] = []
    fr = frases(ps)
    fim_frase = {f[-1] for f in fr}

    # 1. frase repetida: a primeira tentativa sai, fica a última (normalmente a melhor)
    removidas: set[int] = set()
    for k in range(len(fr) - 1):
        a = _norm(" ".join(ps[i].texto for i in fr[k]))
        b = _norm(" ".join(ps[i].texto for i in fr[k + 1]))
        if len(a.split()) < 3:
            continue
        r = difflib.SequenceMatcher(None, a, b).ratio()
        prefixo = b.startswith(a[: max(12, len(a) // 2)])
        if r >= similar or (prefixo and len(a) <= len(b)):
            ini, fim = ps[fr[k][0]].ini, ps[fr[k + 1][0]].ini
            removidas.update(fr[k])
            itens.append({"tipo": "repetida", "acao": "remover", "ini": ini, "fim": fim,
                          "texto": " ".join(ps[i].texto for i in fr[k]),
                          "motivo": f"a frase se repete logo depois ({int(r * 100)}% igual); fica a segunda"})

    # 2. muleta isolada ("ãh", "hum")
    for i, p in enumerate(ps):
        if i in removidas:
            continue
        if _norm(p.texto) in MULETAS.get(lingua, MULETAS["pt"]):
            itens.append({"tipo": "muleta", "acao": "remover", "ini": p.ini, "fim": p.fim,
                          "texto": p.texto, "motivo": "muleta sem sentido"})
            removidas.add(i)

    # 3. pausas: no meio da frase encurtam para `meio`; entre frases, para `respiro`
    vivos = [i for i in range(len(ps)) if i not in removidas]
    for k_, (a_, b_) in enumerate(zip(vivos, vivos[1:])):
        gap = ps[b_].ini - ps[a_].fim
        if gap <= pausa_max:
            continue
        fica = respiro if a_ in fim_frase else meio
        corte_ini = ps[a_].fim + fica / 2
        corte_fim = ps[b_].ini - fica / 2
        antes = " ".join(ps[i].texto for i in vivos[max(0, k_ - 4): k_ + 1])
        itens.append({"tipo": "pausa", "acao": "encurtar", "ini": corte_ini, "fim": corte_fim,
                      "texto": f"…{antes} ⏸ {gap:.1f} s",
                      "motivo": f"pausa de {gap:.1f} s {'entre frases' if a_ in fim_frase else 'no meio da frase'}"
                                f"; fica {fica:.2f} s"})

    itens.sort(key=lambda x: x["ini"])
    for n, it in enumerate(itens, 1):
        it["id"] = n
        it["ini"], it["fim"] = round(it["ini"], 3), round(it["fim"], 3)
        it["status"] = "proposto"
    return itens


def _protegidos(plano: dict) -> list[tuple[float, float]]:
    """Trechos que o dono mandou manter (item recusado ou restaurado). Nenhum outro corte pode entrar neles:
    uma pausa calculada sem a palavra recusada não pode levar a palavra junto (caso real: "um tornado")."""
    return sorted((it["ini"], it["fim"]) for it in plano["itens"]
                  if it["status"] in ("recusado", "restaurado") and it.get("tipo") != "pausa")


def cortes_ativos(plano: dict) -> list[tuple[float, float]]:
    out = []
    prot = _protegidos(plano)
    for it in plano["itens"]:
        if it["status"] not in ("proposto", "aprovado") or it["fim"] <= it["ini"]:
            continue
        partes = [(it["ini"], it["fim"])]
        for pa, pb in prot:
            novo = []
            for a, b in partes:
                if pb <= a or pa >= b:
                    novo.append((a, b))
                    continue
                if a < pa:
                    novo.append((a, pa))
                if pb < b:
                    novo.append((pb, b))
            partes = novo
        out += [(a, b) for a, b in partes if b - a > 0.04]
    return sorted(out)


def trechos_mantidos(plano: dict) -> list[tuple[float, float]]:
    """Complemento dos cortes dentro de [0, duração]."""
    dur = plano["duracao"]
    out, t = [], 0.0
    for a, b in cortes_ativos(plano):
        a, b = max(a, t), min(b, dur)
        if a > t:
            out.append((round(t, 3), round(a, 3)))
        t = max(t, b)
    if t < dur:
        out.append((round(t, 3), round(dur, 3)))
    return [x for x in out if x[1] - x[0] > 0.04]


def mapear(t: float, mantidos: list[tuple[float, float]]) -> float | None:
    """Tempo do bruto -> tempo do rascunho (None se caiu num corte)."""
    acc = 0.0
    for a, b in mantidos:
        if a <= t <= b:
            return acc + (t - a)
        acc += b - a
    return None


def plano_md(plano: dict) -> str:
    dur = plano["duracao"]
    fica = sum(b - a for a, b in trechos_mantidos(plano))
    l = [f"# Plano de edição — {Path(plano['video']).name}", "",
         f"Status: **{'APROVADO' if plano.get('aprovado') else 'aguardando sua aprovação'}** · versão {plano.get('versao', 1)}",
         f"Antes {hms(dur)} · depois {hms(fica)} · sai {hms(dur - fica)} ({len(cortes_ativos(plano))} mudanças ativas)", "",
         "| # | tempo | tipo | o que muda | por quê | status |", "|---|---|---|---|---|---|"]
    prot = _protegidos(plano)
    for it in plano["itens"]:
        st = it["status"]
        if st in ("proposto", "aprovado") and any(a <= it["ini"] and it["fim"] <= b for a, b in prot):
            st += " · sem efeito (dentro de um item recusado)"
        l.append(f"| {it['id']} | {hms(it['ini'])}–{hms(it['fim'])} | {it['tipo']} | {it['texto'][:60]} | {it['motivo']} | {st} |")
    l += ["", "Para aprovar: `python3 editar.py aprovar plano.json` (ou `--recusar 3,7` para manter itens).",
          "Para revisar depois: `python3 editar.py revisar plano.json --restaurar N`."]
    return "\n".join(l) + "\n"


def duracao_video(video: str) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def salvar(plano: dict, caminho: Path) -> None:
    caminho.write_text(json.dumps(plano, ensure_ascii=False, indent=1), encoding="utf-8")
    caminho.with_suffix(".md").write_text(plano_md(plano), encoding="utf-8")


# ---------------------------------------------------------------- legendas
def blocos_legenda(ps: list[Palavra], mantidos, max_pal: int = 7) -> list[tuple[float, float, list[str]]]:
    out, cur = [], []
    for p in ps:
        m = mapear((p.ini + p.fim) / 2, mantidos)
        if m is None:
            continue
        a, b = mapear(p.ini, mantidos), mapear(p.fim, mantidos)
        a = m if a is None else a
        b = m if b is None else b
        cur.append((a, b, p.texto))
        if len(cur) >= max_pal or FIM_DE_FRASE.search(p.texto):
            out.append((cur[0][0], cur[-1][1], [x[2] for x in cur]))
            cur = []
    if cur:
        out.append((cur[0][0], cur[-1][1], [x[2] for x in cur]))
    return out


def _ts(s: float, sep: str = ",") -> str:
    h, r = divmod(max(0.0, s), 3600)
    m, r = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(r):02d}{sep}{int(round((r % 1) * 1000)) % 1000:03d}"


def srt(blocos) -> str:
    return "\n".join(f"{i}\n{_ts(a)} --> {_ts(b)}\n{' '.join(t)}\n" for i, (a, b, t) in enumerate(blocos, 1))


def ass(blocos, destaques: list[str], largura=1280, altura=720) -> str:
    alvo = [_norm(d) for d in destaques if d.strip()]

    def pinta(pal: list[str]) -> str:
        txt = " ".join(pal)
        for d in sorted(alvo, key=len, reverse=True):
            n = len(d.split())
            for i in range(len(pal) - n + 1):
                if _norm(" ".join(pal[i:i + n])) == d:
                    pal = pal[:i] + ["{\\c&H15CCFA&\\b1}" + " ".join(pal[i:i + n]) + "{\\r}"] + pal[i + n:]
                    break
            txt = " ".join(pal)
        return txt

    def t(s):
        h, r = divmod(max(0.0, s), 3600)
        m, r = divmod(r, 60)
        return f"{int(h)}:{int(m):02d}:{r:05.2f}"

    cab = (f"[Script Info]\nScriptType: v4.00+\nPlayResX: {largura}\nPlayResY: {altura}\n\n"
           "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
           "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
           "Alignment, MarginL, MarginR, MarginV, Encoding\n"
           f"Style: Default,DejaVu Sans,{int(altura * 0.055)},&H00FFFFFF,&H00FFFFFF,&H00100C0C,&H80000000,"
           f"1,0,0,0,100,100,0,0,1,3,0,2,60,60,{int(altura * 0.07)},1\n\n"
           "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    return cab + "".join(f"Dialogue: 0,{t(a)},{t(b)},Default,,0,0,0,,{pinta(list(p))}\n" for a, b, p in blocos)


# ---------------------------------------------------------------- render e projeto
def comando_ffmpeg(video: str, saida: str, mantidos, legenda_ass: str | None = None) -> list[str]:
    partes, rot = [], []
    for i, (a, b) in enumerate(mantidos):
        partes.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,"
                      f"afade=t=in:d=0.02,afade=t=out:st={max(0, b - a - 0.02):.3f}:d=0.02[a{i}]")
        rot.append(f"[v{i}][a{i}]")
    filtro = ";".join(partes) + ";" + "".join(rot) + f"concat=n={len(mantidos)}:v=1:a=1[vc][a]"
    if legenda_ass:
        esc = legenda_ass.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
        filtro += f";[vc]ass='{esc}'[v]"
    else:
        filtro += ";[vc]null[v]"
    return ["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-filter_complex", filtro, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "160k", saida]


def tc(s: float, fps: int) -> str:
    f = int(round(s * fps))
    h, f = divmod(f, 3600 * fps)
    m, f = divmod(f, 60 * fps)
    sec, f = divmod(f, fps)
    return f"{h:02d}:{m:02d}:{sec:02d}:{f:02d}"


def edl(plano: dict, fps: int = 30) -> str:
    l = [f"TITLE: {Path(plano['video']).stem} editado", "FCM: NON-DROP FRAME", ""]
    rec = 0.0
    for n, (a, b) in enumerate(trechos_mantidos(plano), 1):
        d = b - a
        l.append(f"{n:03d}  AX       AA/V  C        {tc(a, fps)} {tc(b, fps)} {tc(rec, fps)} {tc(rec + d, fps)}")
        l.append(f"* FROM CLIP NAME: {Path(plano['video']).name}")
        rec += d
    return "\n".join(l) + "\n"


def mlt(plano: dict, fps: int = 30) -> str:
    """Projeto MLT (abre no Shotcut; o Kdenlive importa). Um trecho por corte: dá para puxar a borda e desfazer."""
    v = escape(str(Path(plano["video"]).resolve()))
    ent = "\n".join(f'    <entry producer="bruto" in="{tc(a, fps).rsplit(":", 1)[0]}.{int(round((a % 1) * 1000)):03d}" '
                    f'out="{tc(b, fps).rsplit(":", 1)[0]}.{int(round((b % 1) * 1000)):03d}"/>'
                    for a, b in trechos_mantidos(plano))
    return f"""<?xml version="1.0" encoding="utf-8"?>
<mlt LC_NUMERIC="C" version="7.0.0" title="editar-conversando" producer="main_bin">
  <profile description="automatic" frame_rate_num="{fps}" frame_rate_den="1" progressive="1"/>
  <producer id="bruto">
    <property name="resource">{v}</property>
  </producer>
  <playlist id="main_bin">
    <property name="xml_retain">1</property>
    <entry producer="bruto"/>
  </playlist>
  <playlist id="playlist0">
{ent}
  </playlist>
  <tractor id="tractor0">
    <track producer="playlist0"/>
  </tractor>
</mlt>
"""


# ---------------------------------------------------------------- comandos
def cmd_plano(a) -> int:
    ps = ler_palavras(a.transcricao)
    dur = duracao_video(a.video) if a.video and Path(a.video).exists() else ps[-1].fim + 0.5
    plano = {"video": a.video or "", "transcricao": str(a.transcricao), "duracao": round(dur, 3), "versao": 1,
             "aprovado": False, "regras": {"pausa_max": a.pausa, "respiro": a.respiro},
             "itens": montar_plano(ps, a.pausa, a.respiro, lingua=a.lingua), "historico": ["v1: plano proposto"]}
    saida = Path(a.saida)
    salvar(plano, saida)
    print(plano_md(plano))
    print(f"gravado {saida} e {saida.with_suffix('.md')} — nada foi cortado. Revise e aprove.")
    return 0


def _ids(s: str) -> set[int]:
    return {int(x) for x in s.replace(" ", "").split(",") if x}


def cmd_aprovar(a) -> int:
    p = Path(a.plano)
    plano = json.loads(p.read_text(encoding="utf-8"))
    rec = _ids(a.recusar or "")
    for it in plano["itens"]:
        it["status"] = "recusado" if it["id"] in rec else ("aprovado" if it["status"] == "proposto" else it["status"])
    plano["aprovado"] = True
    plano["historico"].append(f"v{plano['versao']}: aprovado" + (f", recusados {sorted(rec)}" if rec else ""))
    salvar(plano, p)
    print(plano_md(plano))
    return 0


def cmd_aplicar(a) -> int:
    p = Path(a.plano)
    plano = json.loads(p.read_text(encoding="utf-8"))
    if not plano.get("aprovado"):
        print("o plano ainda não foi aprovado: rode `editar.py aprovar` antes (nada foi cortado)", file=sys.stderr)
        return 2
    ps = ler_palavras(plano["transcricao"])
    mant = trechos_mantidos(plano)
    base = Path(a.saida or p.with_name(f"rascunho-v{plano['versao']}.mp4"))
    bl = blocos_legenda(ps, mant)
    base.with_suffix(".srt").write_text(srt(bl), encoding="utf-8")
    w, h = 1280, 720
    if Path(plano["video"]).exists():
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-of", "csv=p=0", plano["video"]], capture_output=True, text=True)
        if r.stdout.strip():
            w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
    destaques = [d for d in (a.destacar or "").split(",") if d.strip()]
    ass_path = base.with_suffix(".ass")
    ass_path.write_text(ass(bl, destaques, w, h), encoding="utf-8")
    cmd = comando_ffmpeg(plano["video"], str(base), mant, None if a.sem_legenda else str(ass_path))
    if a.so_comando:
        print(" ".join(shlex.quote(c) for c in cmd))
        return 0
    subprocess.run(cmd, check=True)
    print(f"rascunho {base} ({hms(duracao_video(str(base)))}) · legenda {base.with_suffix('.srt')} · {len(mant)} trechos")
    return 0


def cmd_revisar(a) -> int:
    p = Path(a.plano)
    plano = json.loads(p.read_text(encoding="utf-8"))
    alvo: set[int] = _ids(a.restaurar or "")
    if a.restaurar_depois:
        ps = ler_palavras(plano["transcricao"])
        chave = _norm(a.restaurar_depois)
        texto = [(_norm(x.texto), x.fim) for x in ps]
        fim_trecho = None
        for i in range(len(texto)):
            junto = " ".join(t for t, _ in texto[i:i + len(chave.split()) + 2])
            if chave and chave in junto:
                fim_trecho = texto[min(len(texto) - 1, i + len(chave.split()) - 1)][1]
                break
        if fim_trecho is None:
            print(f"não achei '{a.restaurar_depois}' na fala", file=sys.stderr)
            return 2
        pausas = [it for it in plano["itens"] if it["tipo"] == "pausa" and it["ini"] >= fim_trecho - 0.05]
        if not pausas:
            print("não há pausa cortada depois desse trecho", file=sys.stderr)
            return 2
        alvo.add(pausas[0]["id"])
    if not alvo:
        print("diga o que restaurar: --restaurar N ou --restaurar-depois 'trecho da fala'", file=sys.stderr)
        return 2
    antes = trechos_mantidos(plano)
    for it in plano["itens"]:
        if it["id"] in alvo:
            it["status"] = "restaurado"
    plano["versao"] += 1
    plano["historico"].append(f"v{plano['versao']}: restaurado {sorted(alvo)}; o resto do plano igual")
    salvar(plano, p)
    depois = trechos_mantidos(plano)
    print(f"revisão v{plano['versao']}: restaurado {sorted(alvo)} · trechos {len(antes)} → {len(depois)} · "
          f"duração {hms(sum(b - a for a, b in antes))} → {hms(sum(b - a for a, b in depois))}")
    print("rode `editar.py aplicar` de novo para o rascunho revisado (legenda acompanha o novo tempo)")
    return 0


def cmd_exportar(a) -> int:
    p = Path(a.plano)
    plano = json.loads(p.read_text(encoding="utf-8"))
    base = p.with_name(a.nome)
    base.with_suffix(".mlt").write_text(mlt(plano, a.fps), encoding="utf-8")
    base.with_suffix(".edl").write_text(edl(plano, a.fps), encoding="utf-8")
    print(f"projeto editável: {base.with_suffix('.mlt')} (Shotcut/Kdenlive) e {base.with_suffix('.edl')} "
          f"(DaVinci Resolve, Premiere) · {len(trechos_mantidos(plano))} trechos, cada corte é uma emenda que você desfaz")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plano")
    s.add_argument("transcricao")
    s.add_argument("--video")
    s.add_argument("--saida", default="plano.json")
    s.add_argument("--pausa", type=float, default=0.6, help="pausa acima disto entra no plano (s)")
    s.add_argument("--respiro", type=float, default=0.45, help="quanto fica de pausa entre frases (s)")
    s.add_argument("--lingua", default="pt", choices=sorted(MULETAS), help="lista de muletas (padrão pt)")
    s.set_defaults(f=cmd_plano)
    s = sub.add_parser("aprovar")
    s.add_argument("plano")
    s.add_argument("--recusar", help="ids que NÃO entram (ex.: 3,7)")
    s.set_defaults(f=cmd_aprovar)
    s = sub.add_parser("aplicar")
    s.add_argument("plano")
    s.add_argument("--saida")
    s.add_argument("--destacar", help="termos destacados na legenda, separados por vírgula")
    s.add_argument("--sem-legenda", action="store_true")
    s.add_argument("--so-comando", action="store_true", help="só imprime o comando ffmpeg")
    s.set_defaults(f=cmd_aplicar)
    s = sub.add_parser("revisar")
    s.add_argument("plano")
    s.add_argument("--restaurar", help="ids do plano a desfazer (ex.: 5)")
    s.add_argument("--restaurar-depois", help="desfaz a pausa cortada logo depois deste trecho da fala")
    s.set_defaults(f=cmd_revisar)
    s = sub.add_parser("exportar")
    s.add_argument("plano")
    s.add_argument("--nome", default="projeto")
    s.add_argument("--fps", type=int, default=30)
    s.set_defaults(f=cmd_exportar)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    raise SystemExit(main())
