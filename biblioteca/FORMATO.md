# Formato das peças

Cada peça é um arquivo JSON. Coordenadas na tela de **576×1024** (x para a direita, y para baixo); o render sai em 1080×1920.

```json
{"nome": "Geladeira", "tipo": "objeto", "descricao": "uma frase",
 "ancora": [x, y],
 "cores": {"nome_da_cor": "#RRGGBB"},
 "itens": [ ... ]}
```

- `ancora`: o ponto da peça que encaixa no `em` de quem a usa. Objeto e personagem: o meio da base (personagem: os pés, em `[0, 0]`, desenhado para cima, com y negativo).
- Os itens são desenhados na ordem: o último fica por cima.

## Formas (uma por item)

| Chave | Valor |
|---|---|
| `elipse` | `[cx, cy, raio_x, raio_y]` |
| `ret` | `[x, y, largura, altura, raio_do_canto]` |
| `d` | caminho: `M x y`, `L x y`, `C x1 y1 x2 y2 x y`, `Q x1 y1 x y`, `Z`, sempre separados por espaço |

## Como pintar

| Chave | Efeito |
|---|---|
| `cor` | preenche. `#RRGGBB` ou um nome de `cores` (da peça ou do estilo); `tinta` é a cor do contorno |
| `alfa` | transparência de `cor`, 0 a 1 |
| `traco` | contorno: `true` usa a espessura do estilo, ou um número |
| `contorno`, `contorno_alfa` | cor do traço (padrão `tinta`) |
| `membro` | braço ou perna: largura do traço grosso ao longo de `d`, pintado de `cor` com borda; `borda` muda a espessura |
| `degrade` | `[y0, cor0, y1, cor1, alfa0, alfa1]` (os alfas são opcionais) |
| `volume` | `[dx, dy]`: 2 tons e luz de borda, só no estilo `noite`. Braços `[4, -1]`, corpo e cabeça `[6, -3]` |

## Outros itens

| Item | Efeito |
|---|---|
| `{"luz": [cx, cy, rx, ry], "cor": ..., "alfa": ...}` | brilho suave |
| `{"peca": "objetos/lanterna", "em": [x, y], "escala": 1, "espelhar": false}` | usa outra peça |
| `"repete": [n, dx, dy]` | repete o item n vezes |
| `"parte": "boca"` | só um rótulo (olho, sobrancelha e boca ficam em itens separados) |

Estilos ficam em `estilos/`, quadros completos em `quadros/`.

## Rosto, expressões e movimento

- Olho, sobrancelha e boca ficam em `rostos/olhos/`, `rostos/sobrancelhas/` e `rostos/boca/`, centrados em `[0,0]`.
- `{expressao}` no nome de uma peça vira a expressão atual: `neutro`, `feliz`, `bravo`, `assustado`, `triste`, `desconfiado` (e `preocupado`, a do quadro aprovado).
- No item `peca`: `"expressao": "bravo"`, `"escala": [sx, sy]`, `"respira": true` e
  `"mov": [{"ini": 0, "dur": 3, "x": 100, "y": 0, "escala": 0.1, "curva": "pico"}]`.
  Valor(t) = base + soma × progresso(t), um termo por movimento, mesmo sobrepostos. `ini` e `dur` em segundos dentro da cena.

## Personagem articulado, poses e animação

- `{"osso": {"de": [x, y], "comp": [a, b], "juntas": ["ombro_e", "cotovelo_e"], "ponta": "maos/aberta"}, "membro": 25, "cor": "blusa"}`: braço ou perna de duas partes.
  Ângulos em graus: 0 aponta para baixo, positivo leva para a direita; o segundo soma ao primeiro.
- `poses/*.json`: `{"juntas": {...}}` ou `{"periodo": s, "ciclo": [{...}, {...}]}` (andar, correr, respirar).
  Juntas: `ombro_`, `cotovelo_`, `quadril_`, `joelho_` (`e`/`d`), `tronco`, `cabeca`, `sobe`.
- No item `peca`: `"pose": "andar"` ou `[{"nome": "parado"}, {"nome": "susto", "ini": 1, "dur": 0.5}]`, `"segura": "objetos/caixa"`,
  `"gira": graus`, `"gira_s": graus_por_segundo`. Em `mov` também vale `gira`, e `curva` pode ser `pico`, `linear`, `sobe` ou `desce`.
- Em qualquer item: `"desde"`/`"ate"` (quando aparece, em segundos) e `"vel": [vx, vy]` com `"volta"` (paisagem passando).
