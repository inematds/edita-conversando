import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "ferramentas"))
import editar as E  # noqa: E402


def W(texto, a, b):
    return {"word": texto, "start": a, "end": b}


# fala de exemplo: frase repetida, uma muleta e duas pausas longas
FALA = [
    W("Primeiro,", 0.0, 0.4), W("organize", 0.5, 0.9), W("suas", 1.0, 1.2), W("ideias", 1.3, 1.7),
    W("antes.", 1.8, 2.1),
    W("Primeiro,", 2.4, 2.8), W("organize", 2.9, 3.3), W("suas", 3.4, 3.6), W("ideias", 3.7, 4.1),
    W("antes.", 4.2, 4.5),
    W("ãh", 6.0, 6.3),
    W("Segundo,", 6.5, 6.9), W("automatize", 7.0, 7.6), W("o", 7.7, 7.8), W("repetido.", 7.9, 8.4),
    W("Terceiro,", 10.4, 10.9), W("revise", 11.0, 11.4), W("tudo.", 11.5, 11.9),
]


class TesteEditar(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.tr = self.tmp / "words.json"
        self.tr.write_text(json.dumps(FALA))

    def plano(self, **kw):
        ps = E.ler_palavras(self.tr)
        return {"video": "x.mp4", "transcricao": str(self.tr), "duracao": 12.5, "versao": 1, "aprovado": False,
                "itens": E.montar_plano(ps, **kw), "historico": []}

    def test_le_whisper_com_segmentos(self):
        p = self.tmp / "w.json"
        p.write_text(json.dumps({"segments": [{"words": FALA[:3]}, {"words": FALA[3:5]}]}))
        self.assertEqual(len(E.ler_palavras(p)), 5)

    def test_acha_repetida_muleta_e_pausas(self):
        tipos = [it["tipo"] for it in self.plano()["itens"]]
        self.assertIn("repetida", tipos)
        self.assertIn("muleta", tipos)
        self.assertGreaterEqual(tipos.count("pausa"), 1)

    def test_repetida_tira_a_primeira(self):
        rep = [it for it in self.plano()["itens"] if it["tipo"] == "repetida"][0]
        self.assertEqual(rep["ini"], 0.0)
        self.assertAlmostEqual(rep["fim"], 2.4)

    def test_pausa_entre_frases_deixa_respiro(self):
        pa = [it for it in self.plano(respiro=0.5)["itens"] if it["tipo"] == "pausa" and it["ini"] > 8][0]
        self.assertAlmostEqual(pa["ini"], 8.4 + 0.25, places=3)
        self.assertAlmostEqual(pa["fim"], 10.4 - 0.25, places=3)

    def test_ids_em_ordem_e_status_proposto(self):
        it = self.plano()["itens"]
        self.assertEqual([x["id"] for x in it], list(range(1, len(it) + 1)))
        self.assertTrue(all(x["status"] == "proposto" for x in it))

    def test_mantidos_e_mapa(self):
        pl = self.plano()
        mant = E.trechos_mantidos(pl)
        self.assertGreater(mant[0][0], 2.0)  # a primeira tentativa saiu
        self.assertEqual(E.mapear(mant[0][0], mant), 0.0)
        self.assertIsNone(E.mapear(1.0, mant))

    def test_aplicar_sem_aprovar_recusa(self):
        pl = self.plano()
        p = self.tmp / "plano.json"
        E.salvar(pl, p)
        self.assertEqual(E.main(["aplicar", str(p), "--so-comando"]), 2)

    def test_recusar_mantem_item(self):
        pl = self.plano()
        p = self.tmp / "plano.json"
        E.salvar(pl, p)
        rep = [it for it in pl["itens"] if it["tipo"] == "repetida"][0]["id"]
        E.main(["aprovar", str(p), "--recusar", str(rep)])
        pl2 = json.loads(p.read_text())
        self.assertTrue(pl2["aprovado"])
        self.assertEqual(E.trechos_mantidos(pl2)[0][0], 0.0)

    def test_revisao_pontual_so_muda_um_item(self):
        pl = self.plano()
        p = self.tmp / "plano.json"
        E.salvar(pl, p)
        E.main(["aprovar", str(p)])
        antes = json.loads(p.read_text())
        self.assertEqual(E.main(["revisar", str(p), "--restaurar-depois", "o repetido"]), 0)
        depois = json.loads(p.read_text())
        mud = [(a["id"], a["status"], b["status"]) for a, b in zip(antes["itens"], depois["itens"]) if a["status"] != b["status"]]
        self.assertEqual(len(mud), 1)
        self.assertEqual(mud[0][2], "restaurado")
        self.assertEqual(depois["versao"], 2)

    def test_legenda_acompanha_o_corte(self):
        pl = self.plano()
        bl = E.blocos_legenda(E.ler_palavras(self.tr), E.trechos_mantidos(pl))
        self.assertTrue(bl[0][0] < 0.5)  # começa no início do rascunho
        self.assertNotIn("ãh", " ".join(" ".join(b[2]) for b in bl))
        s = E.srt(bl)
        self.assertIn("-->", s)

    def test_um_e_artigo_em_portugues(self):
        # caso real da simulação: o Whisper escreveu "um tornado" e a 1ª versão marcou "um" como muleta
        ps = [E.Palavra(t, i * 0.5, i * 0.5 + 0.4) for i, t in enumerate("encontra um tornado vindo".split())]
        self.assertEqual([x for x in E.montar_plano(ps) if x["tipo"] == "muleta"], [])
        self.assertEqual(len([x for x in E.montar_plano(ps, lingua="en") if x["tipo"] == "muleta"]), 1)

    def test_recusar_palavra_protege_contra_pausa_vizinha(self):
        # caso real: "encontra um tornado" com "um" marcado como muleta (lista em inglês) e uma "pausa" calculada
        # sem o "um" por cima dele. Recusar o "um" tem que mantê-lo no rascunho, mesmo com a pausa aprovada.
        ps = [E.Palavra("encontra", 0.0, 0.5), E.Palavra("um", 1.0, 1.2), E.Palavra("tornado", 1.7, 2.2)]
        itens = E.montar_plano(ps, lingua="en")
        um = [x for x in itens if x["tipo"] == "muleta"][0]
        self.assertTrue(any(x["tipo"] == "pausa" and x["ini"] < um["fim"] and x["fim"] > um["ini"] for x in itens))
        for x in itens:
            x["status"] = "recusado" if x is um else "aprovado"
        pl = {"duracao": 2.5, "itens": itens}
        bl = E.blocos_legenda(ps, E.trechos_mantidos(pl))
        self.assertIn("um", " ".join(" ".join(b[2]) for b in bl))

    def test_ass_destaca_termo(self):
        bl = [(0.0, 1.0, ["Segundo,", "automatize", "o", "repetido."])]
        a = E.ass(bl, ["o repetido"])
        self.assertIn("\\c&H15CCFA&", a)

    def test_projeto_mlt_e_edl(self):
        pl = self.plano()
        raiz = ET.fromstring(E.mlt(pl).split("\n", 1)[1])
        ents = raiz.findall("./playlist[@id='playlist0']/entry")
        self.assertEqual(len(ents), len(E.trechos_mantidos(pl)))
        edl = E.edl(pl)
        self.assertIn("FCM: NON-DROP FRAME", edl)
        self.assertEqual(edl.count("AA/V"), len(ents))

    def test_ponta_a_ponta_com_ffmpeg(self):
        v = self.tmp / "bruto.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=320x180:rate=30:d=12.5",
                        "-f", "lavfi", "-i", "sine=f=300:d=12.5", "-shortest", "-pix_fmt", "yuv420p", str(v)], check=True)
        p = self.tmp / "plano.json"
        self.assertEqual(E.main(["plano", str(self.tr), "--video", str(v), "--saida", str(p)]), 0)
        E.main(["aprovar", str(p)])
        self.assertEqual(E.main(["aplicar", str(p), "--destacar", "repetido"]), 0)
        saida = self.tmp / "rascunho-v1.mp4"
        self.assertTrue(saida.exists())
        dur = E.duracao_video(str(saida))
        esperado = sum(b - a for a, b in E.trechos_mantidos(json.loads(p.read_text())))
        self.assertAlmostEqual(dur, esperado, delta=0.25)
        self.assertLess(dur, 12.0)
        self.assertEqual(E.main(["exportar", str(p)]), 0)
        self.assertTrue((self.tmp / "projeto.mlt").exists())


if __name__ == "__main__":
    unittest.main()
