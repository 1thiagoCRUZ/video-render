// desenhar video  <biblioteca> <montagem.json>                    quadros crus do video na saida padrao
// desenhar quadro <biblioteca> <quadros/nome> <saida.ppm>        quadro completo (1080x1920)
// desenhar peca   <biblioteca> <tipo/nome>    <saida.ppm> [estilo] [expressao]  previa de uma peca (576x576); valida o arquivo
#include <cstring>
#include <iostream>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include "pecas.hpp"

using namespace motor;

// Monta o video: cada cena tem seu intervalo no tempo do audio; escreve quadros RGB crus na saida padrao.
// Camera: valor(t) = base + soma(termo x progresso(t)), com termos que se sobrepoem.
static void video(Biblioteca& bib, const Json& m) {
#ifdef _WIN32
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    const int w = int(m.em("largura").num()), h = int(m.em("altura").num()), fps = int(m.em("fps").num());
    long quadro = 0;
    for (const Json& c : m.em("cenas").lista(1)) {
        bib.usaEstilo(c.em("estilo").texto());
        const float ini = c.em("inicio").num(), fim = c.em("fim").num();
        const auto& vin = bib.estilo.em("vinheta").lista(2);
        const long ultimo = std::lround(fim * fps); // pelo relogio do audio: o erro nao acumula
        for (; quadro < ultimo; ++quadro) {
            const float t = float(quadro) / fps - ini;
            bib.tempo = t;
            bib.piscando = std::fmod(float(quadro) / fps + 1.3f, 3.1f) < .12f;
            float zoom = c.em("zoom").num(), px = c.tem("x") ? c.em("x").num() : 0.f, py = c.tem("y") ? c.em("y").num() : 0.f;
            for (const Json& k : c.em("camera").lista()) {
                const float p = progresso(t, k.em("ini").num(), k.em("dur").num());
                if (k.tem("zoom")) zoom += k.em("zoom").num() * p;
                if (k.tem("x")) px += k.em("x").num() * p;
                if (k.tem("y")) py += k.em("y").num() * p;
            }
            // nunca mostra a borda do cenario
            zoom = std::max(zoom, 1.f);
            px = std::clamp(px, -(zoom - 1) * 288, (zoom - 1) * 288);
            py = std::clamp(py, -(zoom - 1) * 512, (zoom - 1) * 512);
            bib.juntas.clear(); bib.segura.clear();
            T cam; cam.sx = cam.sy = zoom; cam.tx = 288 * (1 - zoom) + px; cam.ty = 512 * (1 - zoom) + py;
            Tela tela(w, h, w / 576.f);
            bib.desenhaItens(tela, c, "cena", cam);
            tela.vinheta(vin[0].num(), bib.cor(vin[1], c));
            if (c.em("sobre").tem("itens") && !c.em("sobre").em("itens").v.empty()) bib.desenhaItens(tela, c.em("sobre"), "sobre", T());
            const auto bytes = tela.bytes();
            if (std::fwrite(bytes.data(), 1, bytes.size(), stdout) != bytes.size()) throw std::runtime_error("saida fechada");
        }
    }
}

int main(int argc, char** argv) {
    if (argc == 4 && std::strcmp(argv[1], "video") == 0) {
        try {
            Biblioteca bib(argv[2]);
            std::ifstream f(argv[3], std::ios::binary);
            if (!f) throw std::runtime_error("montagem nao encontrada");
            std::stringstream ss; ss << f.rdbuf(); const std::string texto = ss.str();
            LeitorJson leitor(texto);
            video(bib, leitor.valor());
            return 0;
        } catch (const std::exception& e) { std::cerr << "erro: " << e.what() << "\n"; return 1; }
    }
    if (argc < 5) { std::cerr << "uso: desenhar quadro|peca <biblioteca> <nome> <saida.ppm> [estilo]\n"; return 1; }
    try {
        Biblioteca bib(argv[2]);
        const std::string nome = argv[3];
        if (std::strcmp(argv[1], "quadro") == 0) {
            const Json& q = bib.ler(nome);
            bib.usaEstilo(q.em("estilo").texto());
            Tela t(1080, 1920, 1.875f);
            bib.desenha(t, nome);
            const auto& v = bib.estilo.em("vinheta").lista(2);
            t.vinheta(v[0].num(), bib.cor(v[1], q));
            if (!t.salva(argv[4])) throw std::runtime_error("nao consegui gravar a imagem");
        } else {
            bib.usaEstilo(argc > 5 ? argv[5] : "dia");
            if (argc > 6) bib.expressao = argv[6];
            if (argc > 7) bib.juntas = bib.poseAtual(argv[7]);
            Tela t(576, 576, 1.f);
            Caixa c; bib.medindo = &c; bib.desenha(t, nome); bib.medindo = nullptr;
            if (c.vazia() || c.x1 - c.x0 < 2 || c.y1 - c.y0 < 2) throw std::runtime_error("a peca nao desenha nada visivel");
            float s = std::min(520.f / (c.x1 - c.x0), 520.f / (c.y1 - c.y0));
            T tr; tr.sx = tr.sy = s; tr.tx = 288 - (c.x0 + c.x1) / 2 * s; tr.ty = 288 - (c.y0 + c.y1) / 2 * s;
            t.cheio(ret(0, 0, 576, 576), bib.cor(bib.estilo.em("fundo_previa"), bib.ler(nome)));
            bib.desenha(t, nome, tr);
            if (!t.salva(argv[4])) throw std::runtime_error("nao consegui gravar a imagem");
            std::cout << "ok " << nome << " largura " << int(c.x1 - c.x0) << " altura " << int(c.y1 - c.y0)
                      << " x0 " << int(c.x0) << " y0 " << int(c.y0) << "\n";
        }
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "erro: " << e.what() << "\n";
        return 1;
    }
}
