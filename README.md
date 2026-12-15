# Render dos videos (Historias Que Parecem Mentira)

Le `jobs/<id>/scenes.json` e `jobs/<id>/audio.pcm` e gera um MP4 vertical 1080x1920 com boneco 2D, legenda com a palavra do momento em amarelo, relogio, chat de celular, camera de vigilancia e zoom.

## Preparar (uma vez)
1. Crie um repositorio **privado** no GitHub e suba o conteudo desta pasta (render.py, library.py, .github/).
2. No repositorio: Settings > Secrets and variables > Actions > New repository secret:
   - `N8N_WEBHOOK_URL`: a URL de producao do webhook "Video pronto" do n8n (termina em /webhook/video-pronto)
   - `N8N_TOKEN`: uma senha qualquer (a mesma que voce vai colocar no no "Confere token" do n8n)
3. Settings > Actions > General > Workflow permissions: marque "Read and write permissions".
4. Crie um token em github.com/settings/tokens (fine-grained): so esse repositorio, permissoes Contents = Read and write e Actions = Read and write.

## Testar no seu computador
    pip install cairocffi   (e ter ffmpeg e a fonte DejaVu instalados)
    python render.py exemplo saida.mp4
Sem `audio.pcm` na pasta, o video sai mudo com tempos estimados.

## Pecas disponiveis
Cenarios, expressoes, poses, props e cameras estao listados no topo de `library.py`. Para criar uma peca nova, escreva a funcao `bg_<nome>` ou `p_<nome>` e inclua o nome na lista correspondente. O prompt do n8n (IA 3 Cenas) tem de listar o mesmo nome.

## Audio
`audio.pcm` = PCM 16 bits, 24 kHz, mono (o formato que a API de voz do Gemini devolve). Cada cena em `scenes.json` traz o campo `bytes` com o tamanho do seu trecho de audio, e o render usa isso para sincronizar a legenda.
