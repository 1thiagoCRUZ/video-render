---
name: analisar-referencia
description: Analisa um vídeo de referência (cores, traço, luz, câmera, cortes e anatomia do roteiro) e entrega em números, atualizando o estilo do projeto. Use sempre que o usuário mandar um vídeo ou link para copiar a técnica, pedir para analisar um vídeo, comparar roteiros ou gráficos de como a história anda.
---

# Analisar uma referência

Copie a técnica, nunca o conteúdo: personagens, cenários e textos do projeto são originais.

## Imagem
1. Extraia quadros com o FFmpeg (PATH em `%LOCALAPPDATA%\Microsoft\WinGet\Links`) numa pasta nova dentro de `out/`.
2. Meça e dê números, não adjetivos: resolução e fps; duração média e mediana dos planos; cortes por minuto; zoom e deslocamento de câmera em %/s; paleta com hex e % da área; espessura do contorno; luz (brilho canto ÷ centro); legenda (posição, palavras por vez, altura, cores).
3. Acrescente ao `estilo.md`, com a data e a mesma organização, e diga o que muda em relação ao atual.
4. Se pedirem comparação, desenhe um quadro com o motor e ponha lado a lado com o da referência, listando as diferenças.

## Roteiro
Transcreva ou use o texto dado. Para cada vídeo: gancho (primeiros 3 s), onde entra cada virada, tamanho das frases, palavras de tensão ao longo do tempo e a pergunta final. Mostre em gráfico (ondas da história) e compare com o prompt do gerador no n8n. O que já foi feito está em `analise/`; reaproveite.

As histórias do projeto devem ser absurdas e ter reviravolta.

## Cuidado
Os JSON do n8n têm token e chaves. Nunca copie esses valores para o repositório, para um arquivo ou para o chat.
