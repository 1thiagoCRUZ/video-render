# Guia de direção das cenas

Este arquivo vai inteiro para o Gemini. Para mudar o jeito dos vídeos, mude aqui.

## Personagem
- História de homem: `personagens/homem_rig_frente` (de frente) ou `personagens/homem_rig_34` (três quartos para a direita; `espelhar` para a esquerda).
- História de mulher: `personagens/bia_rig_frente` ou `personagens/bia_rig_34`.
- O mesmo personagem na história toda, presente em pelo menos 2 de cada 3 cenas, agindo.
- Pés perto de y=950, escala 1.
- Close (escala 1.8 a 2.2, y 1300): só em momento de susto, no máximo 1 a cada 6 cenas, nunca duas seguidas e nunca tapando um objeto.
- A expressão segue a fala. Em suspense ele não sorri.

## O que a fala cita aparece
- Se a fala cita um objeto ou lugar que existe nas peças, ele aparece na cena, grande e visível.
- Quando a cena vem marcada com [mostrar: ...], essas peças entram nela.
- Mostre a ação da fala (pegar, abrir, subir, olhar), não só o objeto parado. Use `segura`, `pose` e `mov`.

## Composição
- Objeto nunca flutua: na mão do personagem, no chão (y perto de 940), sobre um móvel ou preso na parede.
- Relógio, quadro e luz vão ao lado do personagem, nunca atrás da cabeça.
- Objeto e personagem lado a lado, sem um cobrir o outro.
- O cenário muda quando o lugar da ação muda. Evite mais de 4 cenas seguidas no mesmo.
- História de noite ou de suspense: estilo `noite` e cenários escuros.
- Cenas vizinhas com enquadramento diferente (posição, lado, câmera).
- Não cubra o topo (y<200), onde vai a legenda.

## Formato dos itens
Coordenadas na tela de 576×1024, x para a direita e y para baixo. O último item fica por cima.

- `{"peca": "objetos/mesa", "em": [x, y]}`: o ponto é o meio da base da peça. Cenário vai sem `em` e é sempre o primeiro item.
- `"escala": 1`, `"espelhar": true`.
- Personagem: `"expressao": "assustado"`, `"pose": "andar"` (ou uma lista: `[{"nome": "parado_34"}, {"nome": "susto_34", "ini": 1, "dur": 0.5}]`), `"segura": "objetos/telefone"`, `"respira": true`.
- Movimento: `"vai": [dx, dy]` desloca durante a cena; `"cresce": 0.3` aumenta 30%.
- Aparecer e sumir: `"desde": 1.0`, `"ate": 2.0` (segundos dentro da cena).
- Poses terminadas em `_34` só no `homem_rig_34` e no `bia_rig_34`.
