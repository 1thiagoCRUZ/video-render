// Rasterizador 2D minimo, sem dependencias: preenchimento e traco suavizados, gradientes,
// mascaras (para luz de borda) e saida PPM. Compila com MSVC e g++ (C++17).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <vector>

namespace motor {

struct Cor {
    float r, g, b, a;
    Cor(uint32_t hex = 0, float alfa = 1.f)
        : r(float((hex >> 16) & 255)), g(float((hex >> 8) & 255)), b(float(hex & 255)), a(alfa) {}
};

struct P { float x, y; };

// transformacao afim: escala (com espelho) + translacao; suficiente para personagem e camera
struct T {
    float sx = 1, sy = 1, tx = 0, ty = 0, kx = 0, ky = 0; // kx, ky: parte de rotacao
    P ap(P p) const { return {p.x * sx + p.y * kx + tx, p.x * ky + p.y * sy + ty}; }
    T vezes(const T& f) const {
        return {sx * f.sx + kx * f.ky, ky * f.kx + sy * f.sy, sx * f.tx + kx * f.ty + tx, ky * f.tx + sy * f.ty + ty,
                sx * f.kx + kx * f.sy, ky * f.sx + sy * f.ky};
    }
    float esc() const { return std::sqrt(std::fabs(sx * sy - kx * ky)); }
};

struct Caminho {
    std::vector<std::vector<P>> partes;
    std::vector<bool> fechada;
    Caminho& m(float x, float y) { partes.push_back({{x, y}}); fechada.push_back(false); return *this; }
    Caminho& l(float x, float y) { partes.back().push_back({x, y}); return *this; }
    Caminho& c(float x1, float y1, float x2, float y2, float x, float y) {
        P a = partes.back().back();
        for (int i = 1; i <= 24; ++i) {
            float t = i / 24.f, u = 1 - t;
            l(u * u * u * a.x + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x,
              u * u * u * a.y + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y);
        }
        return *this;
    }
    Caminho& q(float x1, float y1, float x, float y) {
        P a = partes.back().back();
        return c(a.x + 2.f / 3 * (x1 - a.x), a.y + 2.f / 3 * (y1 - a.y), x + 2.f / 3 * (x1 - x), y + 2.f / 3 * (y1 - y), x, y);
    }
    Caminho& z() { fechada.back() = true; return *this; }
    Caminho& arco(float cx, float cy, float rx, float ry, float a0, float a1) { // graus, horario
        int n = 64;
        for (int i = 0; i <= n; ++i) {
            float a = (a0 + (a1 - a0) * i / n) * 3.14159265f / 180.f;
            float x = cx + rx * std::cos(a), y = cy + ry * std::sin(a);
            if (i == 0 && (partes.empty() || fechada.back())) m(x, y); else l(x, y);
        }
        return *this;
    }
};

inline Caminho elipse(float cx, float cy, float rx, float ry) { Caminho p; p.arco(cx, cy, rx, ry, 0, 360); p.z(); return p; }
inline Caminho ret(float x, float y, float w, float h, float r = 0) {
    Caminho p;
    r = std::min(r, std::min(w, h) / 2);
    if (r <= 0) { p.m(x, y).l(x + w, y).l(x + w, y + h).l(x, y + h).z(); return p; }
    p.m(x + r, y).l(x + w - r, y);
    p.arco(x + w - r, y + r, r, r, 270, 360); p.arco(x + w - r, y + h - r, r, r, 0, 90);
    p.arco(x + r, y + h - r, r, r, 90, 180); p.arco(x + r, y + r, r, r, 180, 270);
    p.z(); return p;
}
inline Caminho poli(std::initializer_list<P> pts) {
    Caminho p; bool primeiro = true;
    for (P q : pts) { if (primeiro) p.m(q.x, q.y); else p.l(q.x, q.y); primeiro = false; }
    p.z(); return p;
}
inline Caminho linha(std::initializer_list<P> pts) {
    Caminho p; bool primeiro = true;
    for (P q : pts) { if (primeiro) p.m(q.x, q.y); else p.l(q.x, q.y); primeiro = false; }
    return p;
}

// mascara de cobertura so do retangulo tocado (x,y globais em em())
struct Mascara {
    int x0 = 0, y0 = 0, w = 0, h = 0; std::vector<float> v;
    void area(float ax, float ay, float bx, float by, int lw, int lh) {
        x0 = std::max(0, int(std::floor(ax))); y0 = std::max(0, int(std::floor(ay)));
        w = std::max(0, std::min(lw, int(std::ceil(bx)) + 1) - x0); h = std::max(0, std::min(lh, int(std::ceil(by)) + 1) - y0);
        v.assign(size_t(w) * h, 0.f);
    }
    float* linha(int y) { return &v[size_t(y - y0) * w]; }
    float em(int x, int y) const { return (x < x0 || y < y0 || x >= x0 + w || y >= y0 + h) ? 0.f : v[size_t(y - y0) * w + (x - x0)]; }
};

struct Tela {
    int w, h; T base; std::vector<float> px; // RGB
    Tela(int w_, int h_, float escala) : w(w_), h(h_), px(size_t(w_) * h_ * 3, 0.f) { base.sx = base.sy = escala; }

    void mistura(int x, int y, const Cor& c, float cov) {
        float a = c.a * cov; if (a <= 0) return;
        float* d = &px[(size_t(y) * w + x) * 3];
        d[0] += (c.r - d[0]) * a; d[1] += (c.g - d[1]) * a; d[2] += (c.b - d[2]) * a;
    }

    Mascara mascara(const Caminho& cam, const T& t = T()) const {
        Mascara mk; T m = base.vezes(t);
        struct Ar { float x0, y0, x1, y1; int dir; };
        std::vector<Ar> ars; float miny = 1e9f, maxy = -1e9f, minx = 1e9f, maxx = -1e9f;
        for (const auto& parte : cam.partes) {
            size_t n = parte.size();
            for (size_t i = 0; i < n; ++i) {
                P a = m.ap(parte[i]), b = m.ap(parte[(i + 1) % n]);
                minx = std::min(minx, std::min(a.x, b.x)); maxx = std::max(maxx, std::max(a.x, b.x));
                if (a.y == b.y) continue;
                int dir = 1; if (a.y > b.y) { std::swap(a, b); dir = -1; }
                ars.push_back({a.x, a.y, b.x, b.y, dir});
                miny = std::min(miny, a.y); maxy = std::max(maxy, b.y);
            }
        }
        if (ars.empty()) return mk;
        mk.area(minx, miny, maxx, maxy, w, h);
        const int S = 4;
        std::vector<std::pair<float, int>> xs;
        for (int y = std::max(0, int(std::floor(miny))); y < std::min(h, int(std::ceil(maxy))) && mk.w > 0; ++y) {
            float* lin = mk.linha(y);
            for (int s = 0; s < S; ++s) {
                float yy = y + (s + .5f) / S; xs.clear();
                for (const Ar& e : ars)
                    if (yy >= e.y0 && yy < e.y1) xs.push_back({e.x0 + (e.x1 - e.x0) * (yy - e.y0) / (e.y1 - e.y0), e.dir});
                std::sort(xs.begin(), xs.end());
                int gira = 0; float ini = 0;
                for (auto& it : xs) {
                    int antes = gira; gira += it.second;
                    if (antes == 0 && gira != 0) ini = it.first;
                    else if (antes != 0 && gira == 0) {
                        float a = std::max(0.f, ini), b = std::min(float(w), it.first);
                        for (int x = int(a); x < w && x < b; ++x)
                            lin[x - mk.x0] += (std::min(b, x + 1.f) - std::max(a, float(x))) / S;
                    }
                }
            }
        }
        for (float& v : mk.v) v = std::min(v, 1.f);
        return mk;
    }

    Mascara mascaraTraco(const Caminho& cam, float larg, const T& t = T()) const {
        Mascara mk; T m = base.vezes(t); float r = larg * m.esc() / 2;
        float minx = 1e9f, miny = 1e9f, maxx = -1e9f, maxy = -1e9f;
        for (const auto& parte : cam.partes)
            for (P q : parte) { P a = m.ap(q); minx = std::min(minx, a.x); miny = std::min(miny, a.y); maxx = std::max(maxx, a.x); maxy = std::max(maxy, a.y); }
        if (maxx < minx) return mk;
        mk.area(minx - r - 1, miny - r - 1, maxx + r + 1, maxy + r + 1, w, h);
        if (mk.w == 0 || mk.h == 0) return mk;
        for (size_t k = 0; k < cam.partes.size(); ++k) {
            const auto& parte = cam.partes[k]; size_t n = parte.size();
            size_t seg = cam.fechada[k] ? n : (n > 1 ? n - 1 : 1);
            for (size_t i = 0; i < seg; ++i) {
                P a = m.ap(parte[i]), b = m.ap(parte[(i + 1) % n]);
                float dx = b.x - a.x, dy = b.y - a.y, len2 = dx * dx + dy * dy;
                int x0 = std::max(0, int(std::min(a.x, b.x) - r - 1)), x1 = std::min(w - 1, int(std::max(a.x, b.x) + r + 1));
                int y0 = std::max(0, int(std::min(a.y, b.y) - r - 1)), y1 = std::min(h - 1, int(std::max(a.y, b.y) + r + 1));
                for (int y = y0; y <= y1; ++y)
                    for (int x = x0; x <= x1; ++x) {
                        float px_ = x + .5f - a.x, py_ = y + .5f - a.y;
                        float u = len2 > 0 ? std::clamp((px_ * dx + py_ * dy) / len2, 0.f, 1.f) : 0.f;
                        float d = std::hypot(px_ - u * dx, py_ - u * dy);
                        float cov = std::clamp(r + .5f - d, 0.f, 1.f);
                        float& v = mk.linha(y)[x - mk.x0];
                        if (cov > v) v = cov;
                    }
            }
        }
        return mk;
    }

    void pinta(const Mascara& mk, const Cor& c) {
        for (int y = mk.y0; y < mk.y0 + mk.h; ++y)
            for (int x = mk.x0; x < mk.x0 + mk.w; ++x)
                if (mk.em(x, y) > 0) mistura(x, y, c, mk.em(x, y));
    }
    void cheio(const Caminho& p, const Cor& c, const T& t = T()) { pinta(mascara(p, t), c); }
    void traco(const Caminho& p, float larg, const Cor& c, const T& t = T()) { pinta(mascaraTraco(p, larg, t), c); }
    void peca(const Caminho& p, const Cor& fill, float larg, const Cor& contorno, const T& t = T()) {
        cheio(p, fill, t); traco(p, larg, contorno, t);
    }
    // membro "salsicha": contorno por baixo, cor por cima
    void membro(const Caminho& p, float larg, float borda, const Cor& fill, const Cor& contorno, const T& t = T()) {
        traco(p, larg + 2 * borda, contorno, t); traco(p, larg, fill, t);
    }
    // gradiente vertical entre y0 e y1 (coordenadas de desenho) dentro de um caminho
    void degrade(const Caminho& p, float y0, const Cor& c0, float y1, const Cor& c1, const T& t = T()) {
        Mascara mk = mascara(p, t); T m = base.vezes(t);
        float a = m.ap({0, y0}).y, b = m.ap({0, y1}).y;
        for (int y = mk.y0; y < mk.y0 + mk.h; ++y) {
            float u = std::clamp((y - a) / (b - a), 0.f, 1.f);
            Cor c = c0; c.r += (c1.r - c0.r) * u; c.g += (c1.g - c0.g) * u; c.b += (c1.b - c0.b) * u; c.a += (c1.a - c0.a) * u;
            for (int x = mk.x0; x < mk.x0 + mk.w; ++x) if (mk.em(x, y) > 0) mistura(x, y, c, mk.em(x, y));
        }
    }
    // luz radial: alfa cheio no centro, zero no raio (queda suave)
    void luz(float cx, float cy, float rx, float ry, const Cor& c, const T& t = T()) {
        T m = base.vezes(t); P o = m.ap({cx, cy}); float ax = rx * std::hypot(m.sx, m.ky), ay = ry * std::hypot(m.kx, m.sy);
        for (int y = std::max(0, int(o.y - ay)); y < std::min(h, int(o.y + ay) + 1); ++y)
            for (int x = std::max(0, int(o.x - ax)); x < std::min(w, int(o.x + ax) + 1); ++x) {
                float d = std::hypot((x - o.x) / ax, (y - o.y) / ay);
                if (d >= 1) continue;
                float k = 1 - d; k = k * k * (3 - 2 * k);
                mistura(x, y, c, k);
            }
    }
    void vinheta(float forca, const Cor& c = Cor(0x000000)) {
        for (int y = 0; y < h; ++y)
            for (int x = 0; x < w; ++x) {
                float nx = (x - w / 2.f) / (w / 2.f), ny = (y - h / 2.f) / (h / 2.f);
                float d = std::sqrt(nx * nx * .75f + ny * ny * .5f);
                float k = std::clamp((d - .35f) / .75f, 0.f, 1.f);
                mistura(x, y, c, forca * k * k * (3 - 2 * k));
            }
    }
    // luz de borda: faixa interna da silhueta no lado da fonte de luz (dx,dy apontam para a luz)
    void borda(const Mascara& mk, float dx, float dy, const Cor& c) {
        int ox = int(std::lround(dx * base.sx)), oy = int(std::lround(dy * base.sy));
        for (int y = mk.y0; y < mk.y0 + mk.h; ++y)
            for (int x = mk.x0; x < mk.x0 + mk.w; ++x) {
                float v = mk.em(x, y);
                if (v > 0) mistura(x, y, c, v * (1 - mk.em(x + ox, y + oy)));
            }
    }

    std::vector<uint8_t> bytes() const {
        std::vector<uint8_t> buf(px.size());
        for (size_t i = 0; i < px.size(); ++i) buf[i] = uint8_t(std::clamp(px[i] + .5f, 0.f, 255.f));
        return buf;
    }
    bool salva(const std::string& nome) const {
        FILE* f = std::fopen(nome.c_str(), "wb"); if (!f) return false;
        std::fprintf(f, "P6\n%d %d\n255\n", w, h);
        const std::vector<uint8_t> buf = bytes();
        std::fwrite(buf.data(), 1, buf.size(), f); std::fclose(f); return true;
    }
};

} // namespace motor
