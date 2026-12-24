# Estilo dos vídeos de referência, em números

Medido em 24/12/2026 quadro a quadro (FFmpeg 9.1 + OpenCV). Coordenadas no quadro original **576×1024** (9:16). Para o render em 1080×1920, multiplique por **1,875**.

- **A** = `17.01.40.mp4` (perfil e_se_o_mundo, "a sombra atrasada"): 2D chapado.
- **B** = `17.02.27.mp4` (perfil studio30s4, "o caçador de vampiros"): 2D com luz dramática.

## 1. Arquivo e ritmo

| Medida | A | B |
|---|---|---|
| Resolução / fps | 576×1024 / 30 | 576×1024 / 24 |
| Duração total / conteúdo (sem o cartão do TikTok) | 122,1 s / 118,1 s | 171,5 s / 167,5 s |
| Planos (cortes detectados) | 24 | 76 |
| Cortes por minuto | 11,7 | 26,9 |
| Duração média do plano | 4,92 s | 2,20 s |
| Mediana | 3,81 s | 1,69 s |
| 25% / 75% dos planos duram até | 2,63 s / 6,84 s | 0,99 s / 2,59 s |
| Menor / maior | 1,73 s / 14,60 s | 0,29 s / 14,04 s |
| Planos < 1 s | 0 | 19 |
| 1 a 2 s | 2 | 24 |
| 2 a 3 s | 6 | 19 |
| 3 a 5 s | 8 | 9 |
| ≥ 5 s | 8 | 5 |
| Quadros repetidos (imagem parada) | 42,7% | 16,2% |

A detecção de cortes é automática: flashes e cortes entre fundos muito parecidos podem contar errado em poucos casos.

## 2. Câmera

| Medida | A | B |
|---|---|---|
| Zoom (mediana, % por segundo) | 1,3 | 1,4 |
| Zoom nos 25% de planos mais fortes | ≥ 3,3 %/s | ≥ 10,7 %/s |
| Planos com zoom (> 0,5 %/s) | 19 de 24 | 59 de 76 |
| Planos com deslocamento > 15 px | 16 de 24 | 41 de 76 |

- **A:** câmera frontal, na altura do personagem. Zoom lento e contínuo de 1 a 3 %/s; nos sustos, aproximação de 8 a 25% no plano (close no rosto).
- **B:** varia o enquadramento a cada corte (geral, médio, close extremo nos olhos, por cima do ombro, de baixo para cima) e usa socos de zoom nas lutas.

## 3. Cores

### A: paleta (10 cores dominantes, % da área)
`#222232` 19,9 · `#414553` 15,6 · `#6A5655` 11,9 · `#09080D` 11,4 · `#C2CFDB` 9,2 · `#8D8378` 8,8 · `#9DA5AE` 7,7 · `#CAB598` 6,8 · `#F4E7CE` 6,6 · `#D1845D` 2,4

Brilho médio 47,6% · saturação média 29,1%.

Cores de peça (amostradas no quadro 42 s):

| Peça | Hex |
|---|---|
| parede (centro / borda de cima) | `#C2CAE2` / `#707584` |
| piso (topo / base) | `#695C52` / `#373029` |
| pele | `#503728` a `#76452C` |
| moletom | `#2C6856` |
| calça | `#282D3A` |
| sapato | `#BDBEC0` |
| cabelo e contorno | `#171009` |
| sombra-personagem | `#565464` |
| pôster / círculo | `#DB775A` / `#EEC78A` |
| cama | `#44557B` |

### B: paleta
`#281F4A` 32,3 · `#181025` 16,9 · `#3C2D69` 16,5 · `#F3E0C9` 8,0 · `#704D4E` 7,4 · `#4B282C` 5,0 · `#907275` 4,7 · `#5E54A7` 4,2 · `#B5ACC0` 3,0 · `#DA8E60` 1,9

Brilho médio 40,9% · saturação média 50,0%. Ou seja: 66% da tela é roxo/anil, com um ponto quente (lua, lâmina, janela) em creme ou laranja.

| Peça | Hex |
|---|---|
| céu | `#1A1438` |
| lua / cratera | `#FDECD0` / `#F6E1BD` |
| chão iluminado | `#61524C` |
| silhuetas do fundo | `#181639` |
| contorno | `#0D0408` |

## 4. Traços

| Medida (em 576 px de largura) | A | B |
|---|---|---|
| Espessura do contorno | ~5 px (9 px no render) | ~4 px (7,5 px no render), com variação |
| Cor do contorno | `#171009` | `#0D0408` |
| Luz de borda (rim light) | não tem | 3 a 4 px, creme, no lado da fonte de luz |
| Sombreado | quase nenhum, cor chapada | 2 tons por peça (luz e sombra dura) |

### Personagem de A
| Medida | Valor |
|---|---|
| Altura total | ~460 px (45% da tela) |
| Largura da cabeça | ~144 px (25% da tela) |
| Proporção | ~3,3 cabeças de altura |
| Olho (branco) | 28×34 px |
| Pupila / brilho | ~19 px / ~7 px |
| Distância entre os centros dos olhos | ~47 px |
| Boca neutra | 29×5 px |
| Membros | "salsicha": traço grosso com contorno, mãos redondas |

### Personagem de B
Cerca de 5 cabeças de altura, pernas finas, nariz desenhado, sobrancelha grossa, olhos menores que em A, roupa em camadas (gola, casaco, cinto).

## 5. Luz

| Medida | A | B |
|---|---|---|
| Brilho dos cantos ÷ centro | 0,74 | 0,81 |
| Parede na horizontal (borda → centro) | 152 → 202 (de 255) | n/a |
| Parede na vertical (topo → 500 px) | 122 → 200 | n/a |
| Fonte de luz | halo radial suave + vinheta | 1 fonte visível (lua, abajur, lâmina) com brilho em volta |
| Sombra no chão | elipse suave sob os pés | sombra dura projetada, comprida |
| Noite | mesma cena escurecida para azul (`#222232`) | roxo fixo + ponto quente |

## 6. Texto na tela

| Medida | A | B |
|---|---|---|
| Posição da legenda (centro) | y ≈ 119 (12%) | y ≈ 548 (53%) |
| Palavras por vez | 1 a 3 | 1 a 2 |
| Fonte | condensada pesada, tipo Oswald, MAIÚSCULAS | geométrica pesada, tipo Montserrat, minúsculas |
| Altura da letra | ~46 px | ~32 px |
| Cor base | branco, contorno escuro | branco, contorno escuro |
| Destaque | amarelo `#FBD23A`, vermelho `#F94B3C` | laranja `#EF5516` com contorno branco (fim de frase) |

Extras de A: cartão fixo no canto inferior direito com um **contador que muda com a história** (x 363–565, y 860–943), etiqueta do dia (`QUARTA`, `SEXTA`) em amarelo perto de y 780 e balões de fala.

## 7. O que copiar para o nosso motor (e o que não)

Copiar a técnica: contorno grosso uniforme, olhos grandes em peças separadas, luz radial + vinheta, zoom contínuo, legenda com palavra destacada, contador narrativo, 2 tons + luz de borda nas cenas noturnas.

Não copiar: os personagens, os cenários, a "sombra atrasada", o caçador de vampiros e os textos. Tudo nosso é original.

Meta de ritmo para os nossos vídeos: **um plano a cada 2 a 3 s** (entre A e B), com nenhum plano parado por mais de 0,5 s.
