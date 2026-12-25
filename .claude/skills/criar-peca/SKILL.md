---
name: criar-peca
description: Desenha à mão uma peça da biblioteca de animação (personagem, objeto ou cenário) em JSON, no estilo do projeto. Use sempre que o usuário pedir um desenho, personagem, objeto ou cenário novo, disser que algo ficou feio ou mal desenhado, ou quando um vídeo precisar de algo que não está na biblioteca.
---

# Criar uma peça

Cada personagem e cada objeto é um arquivo de dados, nunca código, em `biblioteca/{personagens,objetos,cenarios}/`. Assim a pipeline usa a peça sem ninguém pedir de novo.

## Regras
- Leia `biblioteca/FORMATO.md` (formato) e uma peça parecida antes de desenhar. Boas referências: `objetos/geladeira`, `cenarios/saguao_elevador`, `personagens/homem_rig_34`.
- Desenho original: não copie personagem, cenário ou texto de outro vídeo ou marca.
- Escala ao lado do protagonista, que tem 510 de altura na tela de 576×1024. Objeto e personagem: âncora `[0,0]` no meio da base, desenhados para cima (y negativo). Cenário ocupa a tela toda, chão a partir de y=786.
- Precisa funcionar nos estilos `dia` e `noite` (contorno grosso, olhos grandes; à noite, `volume` nas massas principais).
- Cenário noturno usa cores escuras direto, porque o estilo não escurece cor fixa.

## Personagem novo
Copie as peças do homem (`homem_rig_*`, `homem_tronco_*`, `homem_cabeca_*`, `maos/homem_aberta`) e troque cabelo, roupa e cores. O rig precisa de frente e três quartos; olho, sobrancelha e boca são peças separadas em `rostos/`, com as 6 expressões (neutro, feliz, bravo, assustado, triste, desconfiado). Depois ensine `motor/planos.py` a escolhê-lo (hoje só homem e mulher).

## Conferir sempre
```bash
export PYTHONIOENCODING=utf-8 PYTHONDONTWRITEBYTECODE=1
cmd //c 'motor\quadros.bat'
./out/desenhar.exe peca biblioteca objetos/<nome> out/previa.ppm noite
ffmpeg -v error -y -i out/previa.ppm out/previa.png     # leia a imagem; repita com "dia"
python -c "import sys;sys.path.insert(0,'motor');import gerar_peca;gerar_peca.catalogo()"
```
O motor só recusa o que não desenha; se ficou bom, quem diz é a imagem. Salve em UTF-8: um arquivo em outra codificação já derrubou o render inteiro.

Se o objeto for de parede, efeito, veículo ou de chão, inclua o nome na lista certa no topo de `motor/planos.py`, senão ele é posto sobre uma mesa.
