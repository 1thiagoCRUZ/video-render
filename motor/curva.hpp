// Curvas do Editor de Curvas. "pico" = cubic-bezier(0.825, 0, 0.15, 1): arranca devagar,
// dispara no meio (205%/s num percurso de 3 s) e pousa devagar.
#pragma once
#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <string>

namespace motor {

inline double bezier(double x, double x1, double y1, double x2, double y2) {
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    auto f = [](double u, double a, double b) { return 3 * (1 - u) * (1 - u) * u * a + 3 * (1 - u) * u * u * b + u * u * u; };
    double lo = 0, hi = 1;
    for (int i = 0; i < 48; ++i) { const double m = (lo + hi) / 2; if (f(m, x1, x2) < x) lo = m; else hi = m; }
    return f((lo + hi) / 2, y1, y2);
}

// progresso de 0 a 1 de um movimento que comeca em `ini` e dura `dur` segundos
inline float progresso(float t, float ini, float dur, const std::string& curva = "pico") {
    const double x = dur > 0 ? std::clamp((t - ini) / double(dur), 0.0, 1.0) : (t >= ini ? 1.0 : 0.0);
    if (curva == "pico") return float(bezier(x, .825, 0, .15, 1));
    if (curva == "linear") return float(x);
    if (curva == "sobe") return float(x * (2 - x));  // subida de um arremesso
    if (curva == "desce") return float(x * x);       // queda
    throw std::runtime_error("curva desconhecida: " + curva);
}

} // namespace motor
