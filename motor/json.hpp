// Leitor de JSON minimo (o suficiente para os arquivos da biblioteca).
#pragma once
#include <cmath>
#include <cstdlib>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

namespace motor {

struct Json {
    enum Tipo { NULO, BOOL, NUM, TEXTO, LISTA, OBJ } tipo = NULO;
    bool b = false; double n = 0; std::string s;
    std::vector<Json> v; std::map<std::string, Json> o;

    bool tem(const std::string& k) const { return tipo == OBJ && o.count(k); }
    const Json& em(const std::string& k) const {
        auto it = o.find(k); if (it == o.end()) throw std::runtime_error("falta a chave \"" + k + "\""); return it->second;
    }
    float num() const {
        if (tipo != NUM || !std::isfinite(n) || std::fabs(n) > 5000) throw std::runtime_error("numero invalido (limite +-5000)");
        return float(n);
    }
    const std::string& texto() const { if (tipo != TEXTO) throw std::runtime_error("esperava um texto"); return s; }
    const std::vector<Json>& lista(size_t minimo = 0) const {
        if (tipo != LISTA || v.size() < minimo) throw std::runtime_error("esperava uma lista com pelo menos " + std::to_string(minimo) + " itens");
        return v;
    }
};

class LeitorJson {
    const std::string& t; size_t i = 0; int nivel = 0;
    void espaco() { while (i < t.size() && (t[i] == ' ' || t[i] == '\n' || t[i] == '\r' || t[i] == '\t')) ++i; }
    [[noreturn]] void erro(const std::string& m) { throw std::runtime_error("JSON invalido na posicao " + std::to_string(i) + ": " + m); }
    char ver() { espaco(); if (i >= t.size()) erro("fim inesperado"); return t[i]; }
    void exige(char c) { if (ver() != c) erro(std::string("esperava ") + c); ++i; }
    std::string cadeia() {
        exige('"'); std::string r;
        while (i < t.size() && t[i] != '"') {
            char c = t[i++];
            if (c == '\\' && i < t.size()) {
                char e = t[i++];
                if (e == 'n') r += '\n'; else if (e == 't') r += '\t'; else if (e == 'u') { i += 4; r += '?'; } else r += e;
            } else r += c;
        }
        if (i >= t.size()) erro("texto sem fim");
        ++i; return r;
    }
public:
    explicit LeitorJson(const std::string& texto) : t(texto) { if (t.compare(0, 3, "\xEF\xBB\xBF") == 0) i = 3; }
    Json valor() {
        if (++nivel > 32) erro("aninhado demais");
        Json j; char c = ver();
        if (c == '{') {
            ++i; j.tipo = Json::OBJ;
            while (ver() != '}') { std::string k = cadeia(); exige(':'); j.o[k] = valor(); if (ver() != ',') break; ++i; }
            exige('}');
        } else if (c == '[') {
            ++i; j.tipo = Json::LISTA;
            while (ver() != ']') { j.v.push_back(valor()); if (ver() != ',') break; ++i; }
            exige(']');
        } else if (c == '"') { j.tipo = Json::TEXTO; j.s = cadeia(); }
        else if (t.compare(i, 4, "true") == 0) { j.tipo = Json::BOOL; j.b = true; i += 4; }
        else if (t.compare(i, 5, "false") == 0) { j.tipo = Json::BOOL; i += 5; }
        else if (t.compare(i, 4, "null") == 0) { i += 4; }
        else {
            const char* ini = t.c_str() + i; char* fim = nullptr; j.n = std::strtod(ini, &fim);
            if (fim == ini) erro("valor desconhecido");
            j.tipo = Json::NUM; i += size_t(fim - ini);
        }
        --nivel; return j;
    }
};

} // namespace motor
