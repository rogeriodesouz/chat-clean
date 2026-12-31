"""Chat Clean: lê as conversas do Claude Code e gera o painel. Nunca altera nem apaga conversas.

  python chat_clean.py extrair saida.json [--origem PASTA]
  python chat_clean.py painel analise.json painel.html
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CLASSES = "ABCD"

# tipo: (trechos, formato). A regex só roda se um dos trechos existir na linha: há conversas com dezenas de MB.
CREDENCIAIS = {
    "Anthropic/OpenAI": (("sk-",), r"(?<![\w-])sk-[\w-]{20,}"),
    "Groq": (("gsk_",), r"(?<!\w)gsk_\w{30,}"),
    "GitHub": (("ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_"), r"(?<!\w)(?:gh[pousr]_\w{30,}|github_pat_\w{30,})"),
    "Google API": (("AIza",), r"(?<!\w)AIza[\w-]{30,}"),
    "Google OAuth": (("GOCSPX-",), r"GOCSPX-[\w-]{15,}"),
    "AWS": (("AKIA",), r"(?<!\w)AKIA[0-9A-Z]{16}(?!\w)"),
    "Slack": (("xoxa-", "xoxb-", "xoxp-", "xoxr-", "xoxs-"), r"(?<!\w)xox[abprs]-[\w-]{10,}"),
    "Supabase": (("sb_secret_", "sbp_"), r"(?<!\w)(?:sb_secret_[\w-]{10,}|sbp_\w{20,})"),
    "Token JWT": ((".eyJ",), r"(?<!\w)eyJ[\w-]{15,}\.eyJ[\w-]{15,}(?:\.[\w-]+)?"),
    "Chave privada": (("PRIVATE KEY",), r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"),
    "Senha em URL de banco": (("://",), r"(?<=://)[^\s:/@]+:[^\s@/\[\]<>$*{}]{6,}(?=@)"),
}
CREDENCIAIS = {k: (p, re.compile(r)) for k, (p, r) in CREDENCIAIS.items()}
ATRIBUICAO = re.compile(r"(?i)\b(senha|password|secret|token|api[_ -]?key)(\s*[:=]\s*)[^\s,;]{6,}")
AUTOMATICO = ("<task-notification", "<local-command", "<command-name>", "[Request interrupted",
              "This session is being continued", "<side-sessions-event")


def credenciais(texto):
    return {k for k, (p, r) in CREDENCIAIS.items() if any(x in texto for x in p) and r.search(texto)}


def ocultar(texto):
    for p, r in CREDENCIAIS.values():
        if any(x in texto for x in p):
            texto = r.sub("[OCULTO]", texto)
    return ATRIBUICAO.sub(r"\1\2[OCULTO]", texto)


def limpar(texto):
    return re.sub(r"<system-reminder>.*?</system-reminder>", "", texto, flags=re.S).strip()


def ler_conversa(arquivo):
    c = {"id": arquivo.stem, "titulo": "", "data": "", "pasta": "", "pedidos": [], "respostas": [], "credenciais": set()}
    with open(arquivo, encoding="utf-8", errors="replace") as f:
        for linha in f:
            c["credenciais"] |= credenciais(linha)
            if '"tool_result"' in linha and '"type":"user"' in linha:
                continue
            try:
                e = json.loads(linha)
            except json.JSONDecodeError:
                continue
            if not isinstance(e, dict):
                continue
            c["titulo"] = e.get("customTitle") or c["titulo"] or e.get("aiTitle") or ""
            if e.get("isMeta") or e.get("isSidechain") or e.get("type") not in ("user", "assistant"):
                continue
            conteudo = (e.get("message") or {}).get("content")
            if isinstance(conteudo, list):
                conteudo = "\n".join(b.get("text", "") for b in conteudo if isinstance(b, dict) and b.get("type") == "text")
            if not isinstance(conteudo, str) or not (texto := limpar(conteudo)):
                continue
            c["data"] = (e.get("timestamp") or c["data"])[:10]
            c["pasta"] = c["pasta"] or e.get("cwd", "")
            if e["type"] == "assistant":
                c["respostas"].append(texto)
            elif not texto.startswith(AUTOMATICO):
                c["pedidos"].append(texto)
    return c


def marcar_repetidas(conversas):
    """repete: outra conversa que contém 80% ou mais das respostas desta. mesmo_pedido: quantas começam igual."""
    blocos = [set(c["respostas"]) for c in conversas]
    inicio = [c["pedidos"][0][:300] if c["pedidos"] else None for c in conversas]
    for i, c in enumerate(conversas):
        c["repete"], c["exclusivas"] = None, len(blocos[i])
        for j, outro in enumerate(blocos):
            # entre cópias iguais, só a que vem depois na lista é marcada
            if i == j or len(blocos[i]) < 2 or (len(outro), -j) < (len(blocos[i]), -i):
                continue
            so_aqui = len(blocos[i] - outro)
            if so_aqui <= 0.2 * len(blocos[i]) and so_aqui < c["exclusivas"]:
                c["repete"], c["exclusivas"] = conversas[j]["id"], so_aqui
        c["mesmo_pedido"] = inicio.count(inicio[i]) if inicio[i] else 0


def extrair(origem, saida):
    arquivos = sorted(Path(origem).glob("*/*.jsonl"))
    if not arquivos:
        sys.exit(f"Nenhuma conversa encontrada em {origem}")
    conversas = [ler_conversa(a) for a in arquivos]
    conversas.sort(key=lambda c: c["data"], reverse=True)
    marcar_repetidas(conversas)
    for n, c in enumerate(conversas):
        c["n"] = n
        c["credenciais"] = sorted(c["credenciais"])
        c["titulo"] = ocultar(c["titulo"] or (c["pedidos"] or ["(sem texto)"])[0])[:90]
        c["total_pedidos"], c["total_respostas"] = len(c["pedidos"]), len(c["respostas"])
        c["pedidos"] = [ocultar(p)[:500] for p in c["pedidos"][:45]]
        c["respostas"] = [ocultar(r)[:2500] for r in c["respostas"][-2:]]
    Path(saida).write_text(json.dumps(conversas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(conversas)} conversas lidas; {sum(bool(c['repete']) for c in conversas)} repetidas; "
          f"{sum(bool(c['credenciais']) for c in conversas)} com possível credencial.")
    print(f"Arquivo: {saida}\nEle contém trechos das suas conversas. Não publique.")


def painel(analise, saida):
    texto = Path(analise).read_text(encoding="utf-8-sig")
    if tipos := credenciais(texto):
        sys.exit(f"Painel não gerado: a análise contém possível credencial ({', '.join(sorted(tipos))}).")
    d = json.loads(texto)
    for c in d["conversas"]:
        if c["classe"] not in CLASSES or not c.get("motivo"):
            sys.exit(f"Conversa {c.get('n')}: informe a classe (A, B, C ou D) e o motivo.")
    dados = json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")
    modelo = (AQUI / "modelo.html").read_text(encoding="utf-8")
    Path(saida).write_text(modelo.replace("/*DADOS*/null", dados, 1), encoding="utf-8")
    print(f"Painel: {saida}")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    padrao = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    p = argparse.ArgumentParser(description="Audita conversas do Claude Code, somente leitura.")
    s = p.add_subparsers(dest="acao", required=True)
    e = s.add_parser("extrair")
    e.add_argument("saida")
    e.add_argument("--origem", default=padrao)
    g = s.add_parser("painel")
    g.add_argument("analise")
    g.add_argument("saida")
    a = p.parse_args()
    extrair(a.origem, a.saida) if a.acao == "extrair" else painel(a.analise, a.saida)


if __name__ == "__main__":
    main()
