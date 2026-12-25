---
name: dirigir-video
description: Faz um vídeo curto deste projeto com o Claude como diretor, em vez do Gemini, com a qualidade do vídeo teste. Use sempre que o usuário pedir para fazer, montar, renderizar, refazer ou melhorar um vídeo, um roteiro aprovado ou um job (pasta em jobs/), ou reclamar das cenas de um vídeo, mesmo sem citar a skill.
---

# Dirigir um vídeo

Você escreve as cenas olhando o resultado e corrigindo. É isso que separa este caminho do automático, onde o Gemini escolhe planos uma vez só e não vê nada.

O usuário escreve em português e tem limite de uso: trabalhe direto, sem agentes, e olhe folhas de quadros em vez de muitos quadros soltos.

## Antes
Leia `estilo.md` (números do visual), `biblioteca/DIRECAO.md` (critério de cena) e `biblioteca/catalogo.json` (peças que existem). No Git Bash:

```bash
export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Microsoft/WinGet/Links" PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
cmd //c 'motor\quadros.bat'     # compila out/desenhar.exe
git pull --ff-only              # traz os jobs que o n8n enviou
```

## 1. O job
O job é `jobs/<nome>/` com `audio.mp3` e `alignment.json`. Sem nome, use o mais novo e diga qual foi. Se faltar `cenas3s.json`: `python motor/palavras.py jobs/<nome>` (marca o segundo de cada palavra e corta cenas de 2 a 3 s).

Trabalhe numa cópia em `out/direcao/<nome>/`, para não mexer no que o GitHub gravou.

## 2. Rascunho das cenas
Gere um ponto de partida com os planos prontos e depois edite o `visual.json` à mão:

```bash
python .claude/skills/dirigir-video/scripts/esqueleto.py out/direcao/<nome> escolhas.json
```

`escolhas.json`: `{"protagonista": "homem", "cenas": [{"plano": "pega", "lugar": "quarto_noite", "objeto": "telefone", "expressao": "assustado"}]}`, um item por cena (planos em `motor/planos.py`).

Depois, cena a cena, faça o que o automático não faz:
- mostre a ação da fala (o objeto se move, cai, abre, some) com `mov`, `desde`/`ate`, `segura` e `pose` (formato em `biblioteca/FORMATO.md` e no fim do `DIRECAO.md`);
- desenhe a peça que a história cita e não existe (skill `criar-peca`);
- use contador (`cartao`) ou texto (`impacto`) quando a história tiver número ou virada.

## 3. Movimento
Nada fica parado mais de 0,5 s. A curva padrão é a "Pico" (3 s, cubic-bezier(0.825, 0, 0.15, 1), pico de 205 %/s aos 49 %), em `motor/curva.hpp`: `valor(t) = base + soma × progresso(t)`, um termo por movimento, mesmo sobrepostos. A câmera já usa a Pico (`"camera"`: aproxima, afasta, lado, treme). Em ação curta use `linear`, `sobe` ou `desce`.

## 4. Renderizar e revisar
```bash
python motor/montagem.py out/direcao/<nome> --motor "$(pwd -W)/out/desenhar.exe" --saida out/direcao/<nome>/rascunho.mp4
```
Depois siga a skill `revisar-video` (até duas rodadas). Não entregue sem revisar: é o que separa este vídeo do automático.

## 5. Entregar
Envie o rascunho ao usuário (SendUserFile). Aprovado, renderize em `--largura 1080` para `out/<nome>.mp4` (leva uns 8 minutos; rode em segundo plano). Ele posta a partir desse arquivo.

Você não ouve o áudio: diga que a sincronia não foi escutada. Não publique no GitHub nem mude o Notion sem um sim.
