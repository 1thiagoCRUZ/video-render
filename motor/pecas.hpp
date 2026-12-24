// Interpreta os arquivos da biblioteca. O formato esta descrito em biblioteca/FORMATO.md.
// As pecas sao dados (nunca codigo): podem ser geradas por IA sem recompilar nada.
#pragma once
#include <fstream>
#include <set>
#include <sstream>
#include "canvas.hpp"
#include "json.hpp"
#include "curva.hpp"

namespace motor {

struct Caixa {
    float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
    void soma(P p, float m = 0) { x0 = std::min(x0, p.x - m); y0 = std::min(y0, p.y - m); x1 = std::max(x1, p.x + m); y1 = std::max(y1, p.y + m); }
    bool vazia() const { return x1 < x0; }
};

class Biblioteca {
    std::string raiz;
    std::map<std::string, Json> cache;
public:
    Json estilo;
    Caixa* medindo = nullptr; // quando definido, so mede: nada e desenhado
    std::string expressao = "neutro"; // troca {expressao} no nome das pecas
    float tempo = 0;                  // segundos dentro da cena (movimentos e respiracao)
    bool piscando = false;
    std::map<std::string, float> juntas; // angulos (graus) da pose do personagem que esta sendo desenhado
    std::string segura;                  // peca que o personagem carrega

    explicit Biblioteca(std::string r) : raiz(std::move(r)) {}

    const Json& ler(const std::string& nome) {
        for (char c : nome)
            if (!((c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '_' || c == '/'))
                throw std::runtime_error("nome de peca invalido: " + nome);
        auto it = cache.find(nome);
        if (it != cache.end()) return it->second;
        std::ifstream f(raiz + "/" + nome + ".json", std::ios::binary);
        if (!f) throw std::runtime_error("peca nao encontrada: " + nome);
        std::stringstream ss; ss << f.rdbuf(); std::string texto = ss.str();
        LeitorJson leitor(texto);
        return cache[nome] = leitor.valor();
    }

    void usaEstilo(const std::string& nome) { estilo = ler("estilos/" + nome); }

    Cor cor(const Json& j, const Json& peca, float alfa = 1) const {
        std::string nome = j.texto();
        for (int i = 0; i < 3 && !nome.empty() && nome[0] != '#'; ++i) {
            if (peca.tem("cores") && peca.em("cores").tem(nome)) nome = peca.em("cores").em(nome).texto();
            else if (estilo.tem("cores") && estilo.em("cores").tem(nome)) nome = estilo.em("cores").em(nome).texto();
            else if (nome == "tinta") nome = estilo.em("tinta").texto();
            else break;
        }
        if (nome.size() != 7 || nome[0] != '#' || nome.find_first_not_of("0123456789abcdefABCDEF", 1) != std::string::npos)
            throw std::runtime_error("cor desconhecida: " + nome);
        return Cor(uint32_t(std::strtoul(nome.c_str() + 1, nullptr, 16)), alfa);
    }

    static Caminho caminho(const std::string& d) {
        std::istringstream in(d); std::string cmd; Caminho p; bool aberto = false; int passos = 0;
        auto n = [&]() { float v; if (!(in >> v) || !std::isfinite(v) || std::fabs(v) > 5000) throw std::runtime_error("numero invalido no caminho: " + d); return v; };
        while (in >> cmd) {
            if (++passos > 400) throw std::runtime_error("caminho longo demais");
            if (cmd == "M") { float x = n(), y = n(); p.m(x, y); aberto = true; continue; }
            if (!aberto) throw std::runtime_error("caminho precisa comecar com M: " + d);
            if (cmd == "L") { float x = n(), y = n(); p.l(x, y); }
            else if (cmd == "C") { float a = n(), b = n(), c = n(), e = n(), x = n(), y = n(); p.c(a, b, c, e, x, y); }
            else if (cmd == "Q") { float a = n(), b = n(), x = n(), y = n(); p.q(a, b, x, y); }
            else if (cmd == "Z") p.z();
            else throw std::runtime_error("comando de caminho desconhecido: " + cmd + " (use M L C Q Z, separados por espaco)");
        }
        if (!aberto) throw std::runtime_error("caminho vazio");
        return p;
    }

    // angulos da pose no tempo atual (para previas e fichas)
    std::map<std::string, float> poseAtual(const std::string& nome) { return poseNoTempo(nome); }

    void desenha(Tela& t, const std::string& nome, const T& tr = T(), int fundo = 0) {
        if (fundo > 8) throw std::runtime_error("pecas aninhadas demais (ciclo?): " + nome);
        desenhaItens(t, ler(nome), nome, tr, fundo);
    }

    void desenhaItens(Tela& t, const Json& peca, const std::string& nome, const T& tr, int fundo = 0) {
        const auto& itens = peca.em("itens").lista(1);
        if (itens.size() > 600) throw std::runtime_error("itens demais em " + nome);
        for (size_t k = 0; k < itens.size(); ++k) {
            try {
                int vezes = 1; float dx = 0, dy = 0;
                if (itens[k].tem("repete")) {
                    const auto& r = itens[k].em("repete").lista(3);
                    vezes = int(r[0].num()); dx = r[1].num(); dy = r[2].num();
                    if (vezes < 1 || vezes > 200) throw std::runtime_error("repete: de 1 a 200");
                }
                const Json& it = itens[k];
                if (it.tem("desde") && tempo < it.em("desde").num()) continue;
                if (it.tem("ate") && tempo >= it.em("ate").num()) continue;
                float ox = 0, oy = 0; // rolagem continua (paisagem passando)
                if (it.tem("vel")) {
                    const auto& v = it.em("vel").lista(2); ox = v[0].num() * tempo; oy = v[1].num() * tempo;
                    if (it.tem("volta")) { const float p = std::max(1.f, it.em("volta").num()); ox = std::fmod(ox, p); oy = std::fmod(oy, p); }
                }
                for (int i = 0; i < vezes; ++i) {
                    T passo; passo.tx = dx * i + ox; passo.ty = dy * i + oy;
                    item(t, peca, it, i || ox || oy ? tr.vezes(passo) : tr, fundo);
                }
            } catch (const std::runtime_error& e) {
                throw std::runtime_error(nome + ", item " + std::to_string(k + 1) + ": " + e.what());
            }
        }
    }

private:
    // angulo positivo leva o que esta pendurado para a direita da tela
    static T rotacao(float graus) {
        const float a = graus * 3.14159265f / 180.f;
        T r; r.sx = r.sy = std::cos(a); r.kx = std::sin(a); r.ky = -std::sin(a); return r;
    }

    float angulo(const std::string& junta) const { auto it = juntas.find(junta); return it == juntas.end() ? 0.f : it->second; }

    // uma pose e um conjunto fixo de angulos, ou um ciclo de poses (andar, correr, respirar)
    std::map<std::string, float> poseNoTempo(const std::string& nome) {
        const Json& p = ler("poses/" + nome);
        std::map<std::string, float> r;
        if (!p.tem("ciclo")) {
            for (const auto& kv : p.em("juntas").o) r[kv.first] = kv.second.num();
            return r;
        }
        const auto& quadros = p.em("ciclo").lista(2);
        const float periodo = std::max(.1f, p.em("periodo").num());
        float u = std::fmod(tempo / periodo, 1.f); if (u < 0) u += 1;
        const float pos = u * float(quadros.size());
        const size_t i = size_t(pos) % quadros.size(), j = (i + 1) % quadros.size();
        const float k = .5f - .5f * std::cos((pos - std::floor(pos)) * 3.14159265f);
        for (const auto& kv : quadros[i].o) r[kv.first] += kv.second.num() * (1 - k);
        for (const auto& kv : quadros[j].o) r[kv.first] += kv.second.num() * k;
        return r;
    }

    // "pose": "nome" ou [{"nome": "parado"}, {"nome": "jogar", "ini": 0.8, "dur": 0.6}], trocando pela curva Pico
    std::map<std::string, float> pose(const Json& j) {
        if (j.tipo == Json::TEXTO) return poseNoTempo(j.s);
        std::map<std::string, float> atual;
        bool primeira = true;
        for (const Json& p : j.lista(1)) {
            const auto alvo = poseNoTempo(p.em("nome").texto());
            if (primeira) { atual = alvo; primeira = false; continue; }
            const float k = progresso(tempo, p.em("ini").num(), p.em("dur").num());
            for (auto& kv : atual) if (!alvo.count(kv.first)) kv.second *= 1 - k;
            for (const auto& kv : alvo) atual[kv.first] += (kv.second - atual[kv.first]) * k;
        }
        return atual;
    }

    // braco ou perna com duas partes: um traco so (sem emenda) e a mao ou o pe na ponta
    void osso(Tela& t, const Json& peca, const Json& it, const T& tr, int fundo) {
        const Json& o = it.em("osso");
        const auto& de = o.em("de").lista(2); const auto& comp = o.em("comp").lista(2); const auto& nomes = o.em("juntas").lista(2);
        const float g = 3.14159265f / 180.f;
        const float a1 = angulo(nomes[0].texto()), a2 = a1 + angulo(nomes[1].texto());
        const P p0{de[0].num(), de[1].num()};
        const P p1{p0.x + std::sin(a1 * g) * comp[0].num(), p0.y + std::cos(a1 * g) * comp[0].num()};
        const P p2{p1.x + std::sin(a2 * g) * comp[1].num(), p1.y + std::cos(a2 * g) * comp[1].num()};
        auto mistura = [](P a, P b, float k) { return P{a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k}; };
        const P antes = mistura(p1, p0, .28f), depois = mistura(p1, p2, .28f);
        Caminho c; c.m(p0.x, p0.y); c.l(antes.x, antes.y); c.q(p1.x, p1.y, depois.x, depois.y); c.l(p2.x, p2.y);
        const float larg = it.em("membro").num(), K = estilo.em("contorno").num();
        const Cor fill = cor(it.em("cor"), peca), linhaCor = cor(estilo.em("tinta"), peca);
        if (medindo) { for (P q : c.partes[0]) medindo->soma(tr.ap(q), (larg / 2 + K) * tr.esc()); }
        else if (estilo.tem("luz_de_borda") && estilo.em("luz_de_borda").b) {
            t.traco(c, larg + 2 * K, linhaCor, tr);
            Mascara mk = t.mascaraTraco(c, larg, tr);
            t.pinta(mk, fill);
            t.borda(mk, -8, 2, cor(estilo.em("cor_sombra"), peca, .42f));
            t.borda(mk, 4, -1, cor(estilo.em("cor_borda"), peca, .85f));
        } else t.membro(c, larg, K, fill, linhaCor, tr);
        if (o.tem("ponta")) {
            T para; para.tx = p2.x; para.ty = p2.y;
            T esc; esc.sx = o.tem("espelha_ponta") && o.em("espelha_ponta").b ? -1.f : 1.f;
            desenha(t, o.em("ponta").texto(), tr.vezes(para.vezes(rotacao(a2)).vezes(esc)), fundo + 1);
        }
    }

    void item(Tela& t, const Json& peca, const Json& it, const T& tr, int fundo) {
        static const std::set<std::string> chaves = {"parte", "repete", "peca", "em", "escala", "espelhar", "d", "elipse", "ret",
            "cor", "alfa", "traco", "contorno", "contorno_alfa", "membro", "borda", "degrade", "volume", "luz", "estrelas",
            "expressao", "mov", "respira", "desde", "ate", "vel", "volta", "gira", "gira_s", "junta", "pose", "segura",
            "segurado", "osso"};
        for (const auto& kv : it.o)
            if (!chaves.count(kv.first)) throw std::runtime_error("chave desconhecida: " + kv.first);

        if (it.tem("osso")) { osso(t, peca, it, tr, fundo); return; }
        if (it.tem("segurado")) { // o que o personagem carrega, no lugar marcado pela peca
            if (segura.empty()) return;
            const auto& a = it.em("em").lista(2);
            T f; f.sx = f.sy = it.tem("escala") ? it.em("escala").num() : 1.f; f.tx = a[0].num(); f.ty = a[1].num();
            const Json& outra = ler(segura);
            if (outra.tem("ancora")) { f.tx -= outra.em("ancora").v.at(0).num() * f.sx; f.ty -= outra.em("ancora").v.at(1).num() * f.sy; }
            desenha(t, segura, tr.vezes(f), fundo + 1);
            return;
        }
        if (it.tem("peca")) {
            const std::map<std::string, float> poseAntes = juntas;
            const std::string seguraAntes = segura;
            if (it.tem("pose")) juntas = pose(it.em("pose"));
            if (it.tem("segura")) segura = it.em("segura").texto();
            const std::string antes = expressao;
            if (it.tem("expressao")) expressao = it.em("expressao").texto();
            std::string nome = it.em("peca").texto();
            const size_t onde = nome.find("{expressao}");
            if (onde != std::string::npos)
                nome.replace(onde, 11, piscando && nome.compare(0, 13, "rostos/olhos/") == 0 ? std::string("fechado") : expressao);
            const Json& outra = ler(nome);
            float ax = 0, ay = 0;
            if (outra.tem("ancora")) { const auto& a = outra.em("ancora").lista(2); ax = a[0].num(); ay = a[1].num(); }
            float ex = ax, ey = ay;
            if (it.tem("em")) { const auto& a = it.em("em").lista(2); ex = a[0].num(); ey = a[1].num(); }
            float sx = 1, sy = 1;
            float giro = it.tem("gira") ? it.em("gira").num() : 0.f;
            if (it.tem("gira_s")) giro += std::fmod(it.em("gira_s").num() * tempo, 360.f);
            if (it.tem("junta")) {
                const std::string& j = it.em("junta").texto();
                if (j == "corpo") ey += angulo("sobe"); else giro += angulo(j);
            }
            if (it.tem("escala")) {
                const Json& e = it.em("escala");
                if (e.tipo == Json::LISTA) { sx = e.lista(2)[0].num(); sy = e.v[1].num(); } else sx = sy = e.num();
            }
            // movimentos: valor(t) = soma x progresso(t), um termo por movimento, mesmo quando se sobrepoem
            if (it.tem("mov")) {
                float ganho = 0;
                for (const Json& m : it.em("mov").lista()) {
                    const float k = progresso(tempo, m.em("ini").num(), m.em("dur").num(), m.tem("curva") ? m.em("curva").texto() : "pico");
                    if (m.tem("x")) ex += m.em("x").num() * k;
                    if (m.tem("y")) ey += m.em("y").num() * k;
                    if (m.tem("escala")) ganho += m.em("escala").num() * k;
                    if (m.tem("gira")) giro += m.em("gira").num() * k;
                }
                sx *= 1 + ganho; sy *= 1 + ganho;
            }
            if (it.tem("respira") && it.em("respira").b) {
                const float r = std::sin(tempo * 6.2831853f / 2.8f);
                sy *= 1 + .007f * r; sx *= 1 - .003f * r;
            }
            T f; f.sx = sx; f.sy = sy; if (it.tem("espelhar") && it.em("espelhar").b) f.sx = -sx;
            // gira em volta da ancora: T(em) x R(giro) x S x T(-ancora)
            T para; para.tx = ex; para.ty = ey;
            T volta; volta.tx = -ax; volta.ty = -ay;
            T escala; escala.sx = f.sx; escala.sy = f.sy;
            const T posto = giro != 0 ? para.vezes(rotacao(giro)).vezes(escala).vezes(volta) : para.vezes(escala).vezes(volta);
            desenha(t, nome, tr.vezes(posto), fundo + 1);
            expressao = antes; juntas = poseAntes; segura = seguraAntes;
            return;
        }
        float alfa = it.tem("alfa") ? it.em("alfa").num() : 1.f;
        if (it.tem("luz")) {
            const auto& l = it.em("luz").lista(4);
            if (medindo) { P c = tr.ap({l[0].num(), l[1].num()}); medindo->soma(c, std::min(l[2].num(), l[3].num()) * .5f * tr.esc()); return; }
            t.luz(l[0].num(), l[1].num(), l[2].num(), l[3].num(), cor(it.em("cor"), peca, alfa), tr);
            return;
        }
        if (it.tem("estrelas")) {
            const Json& e = it.em("estrelas"); const auto& area = e.em("area").lista(2);
            int n = int(e.em("n").num()), w = std::max(1, int(area[0].num())), h = std::max(1, int(area[1].num()));
            float r = e.em("raio").num(); uint32_t s = uint32_t(e.em("semente").num());
            if (medindo) { medindo->soma(tr.ap({0, 0})); medindo->soma(tr.ap({float(w), float(h)})); return; }
            for (int i = 0; i < std::min(n, 500); ++i) {
                s = s * 1103515245u + 12345u; float x = float((s >> 8) % uint32_t(w));
                s = s * 1103515245u + 12345u; float y = float((s >> 8) % uint32_t(h));
                t.cheio(elipse(x, y, r, r), cor(it.em("cor"), peca, alfa), tr);
            }
            return;
        }

        Caminho p;
        if (it.tem("elipse")) { const auto& v = it.em("elipse").lista(4); p = elipse(v[0].num(), v[1].num(), v[2].num(), v[3].num()); }
        else if (it.tem("ret")) { const auto& v = it.em("ret").lista(4); p = ret(v[0].num(), v[1].num(), v[2].num(), v[3].num(), v.size() > 4 ? v[4].num() : 0); }
        else p = caminho(it.em("d").texto());

        const float K = estilo.em("contorno").num();
        const Cor linhaCor = it.tem("contorno") ? cor(it.em("contorno"), peca, it.tem("contorno_alfa") ? it.em("contorno_alfa").num() : 1.f)
                                                : cor(estilo.em("tinta"), peca);
        auto largura = [&](const char* k) { const Json& j = it.em(k); return j.tipo == Json::BOOL ? K : std::min(j.num(), 400.f); };

        if (medindo) {
            float m = it.tem("membro") ? largura("membro") / 2 : it.tem("traco") ? largura("traco") / 2 : 0;
            for (const auto& parte : p.partes) for (P q : parte) medindo->soma(tr.ap(q), m * tr.esc());
            return;
        }
        // volume (2 tons + luz de borda) so existe nos estilos que ligam luz_de_borda
        const bool volume = it.tem("volume") && estilo.tem("luz_de_borda") && estilo.em("luz_de_borda").b;
        float rx = 0, ry = 0;
        if (volume) { const auto& v = it.em("volume").lista(2); rx = v[0].num(); ry = v[1].num(); }

        if (it.tem("membro")) {
            float larg = largura("membro"), b = it.tem("borda") ? it.em("borda").num() : K;
            Cor fill = cor(it.em("cor"), peca, alfa);
            if (!volume) { t.membro(p, larg, b, fill, linhaCor, tr); return; }
            t.traco(p, larg + 2 * b, linhaCor, tr);
            Mascara mk = t.mascaraTraco(p, larg, tr);
            t.pinta(mk, fill);
            t.borda(mk, -8, 2, cor(estilo.em("cor_sombra"), peca, .42f));
            t.borda(mk, rx, ry, cor(estilo.em("cor_borda"), peca, .85f));
            return;
        }
        if (it.tem("degrade")) {
            const auto& g = it.em("degrade").lista(4);
            float a0 = g.size() > 4 ? g[4].num() : 1.f, a1 = g.size() > 5 ? g[5].num() : 1.f;
            t.degrade(p, g[0].num(), cor(g[1], peca, a0), g[2].num(), cor(g[3], peca, a1), tr);
        } else if (it.tem("cor")) {
            if (volume) {
                Mascara mk = t.mascara(p, tr);
                t.pinta(mk, cor(it.em("cor"), peca, alfa));
                t.borda(mk, -14, 6, cor(estilo.em("cor_sombra"), peca, .42f));
                t.borda(mk, rx, ry, cor(estilo.em("cor_borda"), peca, .95f));
            } else t.cheio(p, cor(it.em("cor"), peca, alfa), tr);
        }
        if (it.tem("traco")) t.traco(p, largura("traco"), linhaCor, tr);
    }
};

} // namespace motor
