import json
import tempfile
import unittest
from pathlib import Path

import chat_clean as cc

# montada em partes para não parecer uma chave real em verificadores
CHAVE = "gsk_" + "a1B2" * 10


def linha(tipo, texto, **extra):
    return json.dumps({"type": tipo, "timestamp": "2026-03-10T12:00:00Z", "message": {"content": texto}, **extra},
                      separators=(",", ":"))


class Teste(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        (self.d / "origem/p").mkdir(parents=True)

    def conversa(self, nome, *linhas):
        a = self.d / "origem/p" / f"{nome}.jsonl"
        a.write_text("\n".join(linhas), encoding="utf-8")
        return a

    def extrair(self):
        cc.extrair(self.d / "origem", self.d / "s.json")
        return {c["id"]: c for c in json.loads((self.d / "s.json").read_text(encoding="utf-8"))}

    def test_extrai_oculta_e_nao_altera(self):
        ferramenta = json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "content": CHAVE}]}},
                                separators=(",", ":"))
        a = self.conversa("x", linha("user", f"use {CHAVE}"), "linha quebrada {", "[]", ferramenta,
                          linha("user", "interno", isMeta=True), linha("assistant", [{"type": "text", "text": "feito"}]))
        antes = a.read_bytes()
        c = self.extrair()["x"]
        self.assertEqual((c["total_pedidos"], c["total_respostas"], c["credenciais"]), (1, 1, ["Groq"]))
        self.assertNotIn(CHAVE, (self.d / "s.json").read_text(encoding="utf-8"))
        self.assertEqual(antes, a.read_bytes())

    def test_copias(self):
        r = [linha("assistant", f"resposta {i}") for i in range(6)]
        self.conversa("completa", linha("user", "oi"), *r)
        self.conversa("parte", linha("user", "oi"), *r[:3])
        self.conversa("outra", linha("user", "oi"), linha("assistant", "nada a ver"), linha("assistant", "outro"))
        c = self.extrair()
        self.assertEqual((c["parte"]["repete"], c["parte"]["exclusivas"]), ("completa", 0))
        self.assertIsNone(c["completa"]["repete"])
        self.assertIsNone(c["outra"]["repete"])
        self.assertEqual(c["outra"]["mesmo_pedido"], 3)

    def test_copias_iguais_mantem_uma(self):
        r = [linha("assistant", f"resposta {i}") for i in range(3)]
        self.conversa("a", *r)
        self.conversa("b", *r)
        self.assertEqual(sum(bool(c["repete"]) for c in self.extrair().values()), 1)

    def test_ocultar(self):
        for s in ("sk-" + "a1b2" * 8, "postgres://u:s3nhaForte@h/db", "senha: abcdef123", "AIza" + "x1Y2" * 9,
                  "ghp_" + "a1B2" * 9, "github_pat_" + "a1B2" * 9, "xoxb-" + "1234567890", "sbp_" + "a1b2" * 6,
                  "sb_secret_" + "a1b2" * 4, "eyJ" + "a1B2" * 5 + ".eyJ" + "a1B2" * 5 + ".x", "AKIA" + "A1B2" * 4,
                  "GOCSPX-" + "a1B2" * 5):
            self.assertIn("[OCULTO]", cc.ocultar(s), s)
        for s in ("task-abcdefghijklmnopqrstuvwxyz", "https://exemplo.com/a:b"):
            self.assertEqual(cc.ocultar(s), s)

    def test_painel(self):
        a, h = self.d / "a.json", self.d / "p.html"
        base = {"conversas": [{"n": 0, "classe": "A", "data": "", "titulo": "</script><b>", "motivo": "m"}]}
        a.write_text(json.dumps(base), encoding="utf-8")
        cc.painel(a, h)
        self.assertNotIn("</script><b>", h.read_text(encoding="utf-8"))
        a.write_text(json.dumps(base | {"resumo": CHAVE}), encoding="utf-8")
        self.assertRaises(SystemExit, cc.painel, a, h)
        base["conversas"][0]["classe"] = "Z"
        a.write_text(json.dumps(base), encoding="utf-8")
        self.assertRaises(SystemExit, cc.painel, a, h)


if __name__ == "__main__":
    unittest.main()
