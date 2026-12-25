---
name: revisar-video
description: Confere um vídeo deste projeto pelos quadros e corrige só as cenas ruins, em até duas rodadas. Use sempre que o usuário pedir para olhar, conferir, revisar ou arrumar um vídeo (do n8n, do GitHub ou feito aqui), disser que algo saiu estranho ou pedir "pode conferir" depois de um disparo, e no fim da skill dirigir-video.
---

# Revisar um vídeo

O usuário tem limite de uso: olhe uma folha de quadros, não quadros soltos, e mexa só no que está ruim.

## Pegar o vídeo
```bash
export PATH="$PATH:$(cygpath "$LOCALAPPDATA")/Microsoft/WinGet/Links" PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
git pull --ff-only
```
- Feito pelo GitHub: baixe o MP4 do Release `video-<job>` (repo `1thiagoCRUZ/video-render`) para uma pasta nova em `out/`. Veja também os avisos da execução: "render novo falhou" significa que o vídeo saiu pelo render antigo, e aí não adianta revisar as cenas antes de achar o motivo.
- Feito aqui: está em `out/direcao/<job>/`.

## Folha de quadros
```bash
ffmpeg -v error -y -i <video.mp4> -vf "select='eq(n,0)+gte(t-prev_selected_t,2.49)',scale=216:-1,tile=6x6" -frames:v 1 <pasta>/folha.png
```
Leia a folha ao lado das falas (`cenas3s.json`) e do `visual.json` do job.

## O que procurar
- objeto ou texto sobre o rosto, coisa flutuando, peça cortada;
- objeto repetindo o que o cenário já tem (porta na fachada);
- fala sem a ação ou o objeto na tela;
- cenas vizinhas iguais, protagonista parado muitas cenas seguidas;
- texto na tela que não faz sentido para quem assiste.

## Corrigir (no máximo duas rodadas)
Copie o job para `out/direcao/<job>/`, edite só as cenas ruins no `visual.json` e renderize:
```bash
cmd //c 'motor\quadros.bat'
python motor/montagem.py out/direcao/<job> --motor "$(pwd -W)/out/desenhar.exe" --saida out/direcao/<job>/rascunho.mp4
```
Se o mesmo defeito vier do automático (aparece em vários vídeos), a correção certa é em `motor/planos.py` ou `biblioteca/DIRECAO.md`, para não voltar. Publicar isso precisa de um sim do usuário.

## Relatar
Diga o que corrigiu, o que ainda está ruim e que você não ouviu o áudio.
