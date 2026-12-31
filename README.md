# Chat Clean

Skill em português para o Claude Code que audita o histórico de conversas em modo somente leitura. Ela classifica cada conversa, preserva decisões e projetos e recomenda a limpeza. Não apaga nada.

## O que faz

- Classifica em **A** Essencial, **B** Relevante, **C** Temporário e **D** Descartável, sempre com o motivo.
- Acha conversas que repetem o conteúdo de outra.
- Aponta possíveis credenciais expostas, sem mostrar o valor.
- Orienta o Claude a conferir se cada projeto tem cópia antes de sugerir a exclusão.
- Gera um painel HTML com busca, filtros e as aparências Neural, Arquivo antigo, Claro e Básica.
- Mostra as classes como satélites em órbita: quanto maior, mais conversas; quanto mais perto do Sol, mais importante. Clique num satélite para abrir a lista. O menu "Cena" troca para um relevo com curvas de nível.

Para ver o painel, baixe o repositório e abra `exemplo/painel.html`. Os dados do exemplo são fictícios.

## Instalar

Precisa do Claude Code e do Python 3.9 ou mais novo. Não usa bibliotecas externas.

Windows (PowerShell):

```powershell
git clone https://github.com/rogeriodesouz/chat-clean "$HOME\.claude\skills\chat-clean"
```

macOS e Linux:

```bash
git clone https://github.com/rogeriodesouz/chat-clean ~/.claude/skills/chat-clean
```

Abra uma nova sessão do Claude Code e digite `/chat-clean`.

## Privacidade

- O roteiro em Python roda no seu computador e não acessa a internet.
- Na auditoria, o Claude lê trechos das suas conversas. Esse texto é enviado ao serviço do Claude, como em qualquer sessão.
- Os arquivos gerados contêm trechos das conversas. Não os publique.

## Limites

- Lê só as conversas do Claude Code gravadas neste computador (`~/.claude/projects`). Não lê as conversas do site claude.ai nem de outros serviços.
- Reconhece credenciais pelo formato. Pode errar para mais ou para menos.
- A classificação é feita pelo Claude e precisa da sua revisão.

## Testes

```bash
python -m unittest
```

## Projetos parecidos

[SessionForge](https://github.com/4mGLn/sessionforge), [csesh](https://github.com/ArthurPcd/csesh), [session-knowledge](https://github.com/nameforjt-afk/session-knowledge), [afterpaths](https://github.com/burnssa/afterpaths) e [cc-janitor](https://github.com/CreatmanCEO/cc-janitor).

## Licença

[MIT](LICENSE)
