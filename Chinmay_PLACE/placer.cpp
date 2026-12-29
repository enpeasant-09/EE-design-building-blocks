// Floorplanning algorithms from VLSI, applied to PCB placement.  g++ -O3 -march=native -std=c++17 -o placer placer.cpp
// usage: placer PROBLEM ALGORITHM SECONDS SEED [area | repeat]      placement goes to stdout, statistics to stderr
// Every algorithm sees the same modules, pins, board outline, cost function, legaliser and local search.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <functional>
#include <iostream>
#include <limits>
#include <map>
#include <numeric>
#include <random>
#include <string>
#include <vector>
using namespace std;
using V = vector<double>;
using VI = vector<int>;
const double INF = 1e18, PI = 3.14159265358979323846;

// ---------------------------------------------------------------- problem and cost
struct Pin { int m; double dx, dy; int net; };          // m = -1: fixed pin at dx, dy
struct Noise { int a, b; double d, w; };                 // keep a and b at least d apart (centre to centre)
double W, H;
int N, NN;
V mw, mh;
VI turn;                                                 // 1: may be turned by 90 degrees
vector<Pin> pins;
V nw;
vector<VI> netPins, modPins, modNets, modNoise;
vector<Noise> noise;
bool areaMode = false;
struct Place { V x, y; VI r; };

mt19937_64 rng;
double U() { return uniform_real_distribution<double>(0, 1)(rng); }
int R(int n) { return int(U() * n); }
double gauss() { return normal_distribution<double>(0, 1)(rng); }
using Clock = chrono::steady_clock;
Clock::time_point t0;
double work = -1;                                        // >= 0: time is counted in work done, so that a run can be repeated exactly
inline void did(double microseconds) { if (work >= 0) work += microseconds * 1e-6; }
double now() { return work >= 0 ? work : chrono::duration<double>(Clock::now() - t0).count(); }

inline double wid(int m, int r) { return r & 1 ? mh[m] : mw[m]; }
inline double hei(int m, int r) { return r & 1 ? mw[m] : mh[m]; }
inline void offs(const Pin& p, int r, double& x, double& y) {   // KiCad turn: (x, y) -> (y, -x)
    switch (r) {
        case 0: x = p.dx; y = p.dy; break;
        case 1: x = p.dy; y = -p.dx; break;
        case 2: x = -p.dx; y = -p.dy; break;
        default: x = -p.dy; y = p.dx;
    }
}
inline void at(const Place& P, int i, double& x, double& y) {
    const Pin& p = pins[i];
    if (p.m < 0) { x = p.dx; y = p.dy; return; }
    offs(p, P.r[p.m], x, y);
    x += P.x[p.m]; y += P.y[p.m];
}
double netCost(const Place& P, int n) {
    if (nw[n] == 0 || netPins[n].size() < 2) return 0;
    double a = INF, b = -INF, c = INF, d = -INF, x, y;
    for (int i : netPins[n]) { at(P, i, x, y); a = min(a, x); b = max(b, x); c = min(c, y); d = max(d, y); }
    return nw[n] * (b - a + d - c);
}
inline double noiseCost(const Place& P, const Noise& q) {
    double d = hypot(P.x[q.a] - P.x[q.b], P.y[q.a] - P.y[q.b]);
    return d >= q.d ? 0 : q.w * (1 - d / q.d) * (1 - d / q.d);
}
double wire(const Place& P) { double s = 0; for (int n = 0; n < NN; n++) s += netCost(P, n); return s; }
double cost(const Place& P) { double s = wire(P); for (auto& q : noise) s += noiseCost(P, q); return s; }
double costOf(const Place& P, int m) {
    double s = 0;
    for (int n : modNets[m]) s += netCost(P, n);
    for (int q : modNoise[m]) s += noiseCost(P, noise[q]);
    return s;
}
bool clash(const Place& P, int a, int b) {
    return fabs(P.x[a] - P.x[b]) < (wid(a, P.r[a]) + wid(b, P.r[b])) / 2 - 1e-6 &&
           fabs(P.y[a] - P.y[b]) < (hei(a, P.r[a]) + hei(b, P.r[b])) / 2 - 1e-6;
}
bool inside(const Place& P, int m) {
    double w = wid(m, P.r[m]) / 2, h = hei(m, P.r[m]) / 2;
    return P.x[m] - w > -1e-6 && P.x[m] + w < W + 1e-6 && P.y[m] - h > -1e-6 && P.y[m] + h < H + 1e-6;
}
bool legal(const Place& P) {
    for (int i = 0; i < N; i++) {
        if (!inside(P, i)) return false;
        for (int j = 0; j < i; j++) if (clash(P, i, j)) return false;
    }
    return true;
}
struct Best {
    Place p; double c = INF;
    void see(const Place& P, double k) { if (k < c) { c = k; p = P; } }
} best;
long evals = 0;

Place randomPlace() {
    Place P{V(N), V(N), VI(N)};
    for (int i = 0; i < N; i++) { P.x[i] = U() * W; P.y[i] = U() * H; P.r[i] = turn[i] ? R(4) : 2 * R(2); }
    return P;
}
void clampIn(Place& P, int m) {
    double w = wid(m, P.r[m]) / 2, h = hei(m, P.r[m]) / 2;
    P.x[m] = w * 2 > W ? W / 2 : min(max(P.x[m], w), W - w);
    P.y[m] = h * 2 > H ? H / 2 : min(max(P.y[m], h), H - h);
}
void orient(Place& P, int rounds = 2) {                  // greedy choice of the best of the four turns
    while (rounds--)
        for (int m = 0; m < N; m++) {
            int br = P.r[m]; double b = costOf(P, m) - 1e-9;
            int old = br;
            for (int r = 0; r < 4; r++) {
                if (!turn[m] && ((r ^ old) & 1)) continue;
                P.r[m] = r;
                double c = costOf(P, m);
                if (c < b) b = c, br = r;
            }
            P.r[m] = br;
        }
}

// ---------------------------------------------------------------- blocked map: legal centres on a grid
struct Map {
    double g; int nx, ny; vector<int> d;
    vector<unsigned char> free_;
    void build(const Place& P, const VI& placed, double w, double h, double step) {
        g = step; nx = int(floor((W - w) / g + 1e-6)) + 1; ny = int(floor((H - h) / g + 1e-6)) + 1;
        if (W - w < -1e-6 || H - h < -1e-6) { nx = ny = 0; return; }
        d.assign((nx + 1) * (ny + 1), 0);
        for (int m : placed) {
            double hw = (wid(m, P.r[m]) + w) / 2 - 1e-6, hh = (hei(m, P.r[m]) + h) / 2 - 1e-6;
            int a = max(0, int(floor((P.x[m] - hw - w / 2) / g)) + 1), b = min(nx - 1, int(ceil((P.x[m] + hw - w / 2) / g)) - 1);
            int c = max(0, int(floor((P.y[m] - hh - h / 2) / g)) + 1), e = min(ny - 1, int(ceil((P.y[m] + hh - h / 2) / g)) - 1);
            if (a > b || c > e) continue;
            d[c * (nx + 1) + a]++; d[c * (nx + 1) + b + 1]--; d[(e + 1) * (nx + 1) + a]--; d[(e + 1) * (nx + 1) + b + 1]++;
        }
        free_.assign(nx * ny, 0);
        for (int y = 0; y < ny; y++) {
            int run = 0;
            for (int x = 0; x < nx; x++) {
                run += d[y * (nx + 1) + x];
                int v = run + (y ? acc[x] : 0);
                if (!y) { if (x == 0) acc.assign(nx, 0); v = run; }
                acc[x] = v; free_[y * nx + x] = v == 0;
            }
        }
    }
    VI acc;
    double X(int i, double w) const { return i * g + w / 2; }
    double Y(int j, double h) const { return j * g + h / 2; }
};

// nearest free spot, big modules first
bool legalise(Place& P, int tries = 4) {
    Place Q = P; VI ord(N); iota(ord.begin(), ord.end(), 0);
    double st = max(0.1, min(0.25, min(W, H) / 200));
    for (int t = 0; t < tries; t++) {
        V key(N);
        for (int i = 0; i < N; i++) key[i] = -mw[i] * mh[i] * (t ? exp(gauss() * 0.25 * t) : 1);
        sort(ord.begin(), ord.end(), [&](int a, int b) { return key[a] < key[b]; });
        P = Q; VI done; bool ok = true; did(150.0 * N);
        for (int m : ord) {
            double bd = INF; int br = 0; double bx = 0, by = 0;
            for (int k = 0; k < 2; k++) {
                int r = (Q.r[m] + k) & 3;
                if (k && (!turn[m] || (bd < INF && bd < 16))) break;
                static Map M; double w = wid(m, r), h = hei(m, r);
                M.build(P, done, w, h, st);
                for (int j = 0; j < M.ny; j++) for (int i = 0; i < M.nx; i++) if (M.free_[j * M.nx + i]) {
                    double dx = M.X(i, w) - Q.x[m], dy = M.Y(j, h) - Q.y[m], d = dx * dx + dy * dy + (k ? 16 : 0);
                    if (d < bd) bd = d, br = r, bx = M.X(i, w), by = M.Y(j, h);
                }
            }
            if (bd == INF) { ok = false; break; }
            P.r[m] = br; P.x[m] = bx; P.y[m] = by; done.push_back(m);
        }
        if (ok) return true;
    }
    P = Q; return false;
}

// ---------------------------------------------------------------- annealing schedule shared by all annealers
template <class State, class Eval, class Move>
void anneal(State s, Eval eval, Move move, double tEnd, double hot = 1.0) {
    double start = now(), c = eval(s, 0.0), up = 0; int k = 0;
    { State q = s; double a = c; for (int i = 0; i < 100; i++) { move(q, 0.0); double b = eval(q, 0.0); if (b > a) up += b - a, k++; a = b; } }
    double T0 = hot * (k ? up / k : 1), T1 = T0 * 2e-4 / hot, T = T0, f = 0;
    for (long it = 0;; it++) {
        if (!(it & 15)) {
            f = (now() - start) / max(1e-3, tEnd - start);
            if (f >= 1) break;
            T = T0 * pow(T1 / T0, f);
            if (!(it & 1023)) c = eval(s, f);
        }
        State q = s; move(q, f);
        double b = eval(q, f); evals++; did(1 + 0.02 * N + 0.02 * pins.size());
        if (b <= c || U() < exp((c - b) / T)) { s = std::move(q); c = b; }
    }
}

// lower-left packing -> board position: spare room is spread evenly, which keeps modules apart
double fromPacking(const V& x, const V& y, const VI& r, double pw, double ph, double f, Place& P) {
    if (areaMode) return pw * ph;
    double sx = INF, sy = INF;
    for (int i = 0; i < N; i++) {
        if (x[i] > 1e-9) sx = min(sx, (W - wid(i, r[i])) / x[i]);
        if (y[i] > 1e-9) sy = min(sy, (H - hei(i, r[i])) / y[i]);
    }
    sx = min(max(sx, 1.0), 4.0); sy = min(max(sy, 1.0), 4.0);
    P.x.resize(N); P.y.resize(N); P.r = r;
    for (int i = 0; i < N; i++) { P.x[i] = x[i] * sx + wid(i, r[i]) / 2; P.y[i] = y[i] * sy + hei(i, r[i]) / 2; }
    double c = cost(P), over = max(0.0, pw / W - 1) + max(0.0, ph / H - 1);
    if (over < 1e-9) { best.see(P, c); return c; }
    static double ref = 0; if (!ref) ref = c;
    return c + ref * (0.2 + over * (4 + 30 * f));
}

// ---------------------------------------------------------------- 1. slicing tree: normalised Polish expression
struct Slice { VI e, r; };                               // e: module number, or -1 (cut H) / -2 (cut V)
Slice sliceInit() {
    Slice s; s.r.assign(N, 0); VI o(N); iota(o.begin(), o.end(), 0); shuffle(o.begin(), o.end(), rng);
    int row = max(1, int(round(sqrt(N)))), rows = 0;     // rows of modules, stacked
    for (int i = 0; i < N; i += row) {
        for (int j = i; j < min(N, i + row); j++) { s.e.push_back(o[j]); if (j > i) s.e.push_back(-2); }
        if (rows++) s.e.push_back(-1);
    }
    return s;
}
double sliceEval(Slice& s, double f) {
    static V x, y, w, h; static VI L, Rr, st; int n = s.e.size();
    x.assign(n, 0); y.assign(n, 0); w.resize(n); h.resize(n); L.assign(n, -1); Rr.assign(n, -1); st.clear();
    for (int i = 0; i < n; i++) {
        int e = s.e[i];
        if (e >= 0) { w[i] = wid(e, s.r[e]); h[i] = hei(e, s.r[e]); st.push_back(i); continue; }
        int b = st.back(); st.pop_back(); int a = st.back(); st.pop_back(); L[i] = a; Rr[i] = b;
        if (e == -1) { w[i] = max(w[a], w[b]); h[i] = h[a] + h[b]; } else { w[i] = w[a] + w[b]; h[i] = max(h[a], h[b]); }
        st.push_back(i);
    }
    static V px, py; px.resize(N); py.resize(N); static Place P;
    for (int i = n - 1; i >= 0; i--) {
        int e = s.e[i];
        if (e >= 0) { px[e] = x[i]; py[e] = y[i]; continue; }
        x[L[i]] = x[Rr[i]] = x[i]; y[L[i]] = y[Rr[i]] = y[i];
        if (e == -1) y[Rr[i]] += h[L[i]]; else x[Rr[i]] += w[L[i]];
    }
    double c = fromPacking(px, py, s.r, w[n - 1], h[n - 1], f, P);
    if (areaMode) best.see(Place{px, py, s.r}, c);
    return c;
}
void sliceMove(Slice& s, double) {
    int n = s.e.size();
    for (int tr = 0; tr < 50; tr++) {
        double u = U();
        if (u < 0.2) { int m = R(N), r = turn[m] ? R(4) : (s.r[m] + 2) & 3; s.r[m] = r; return; }
        if (u < 0.45) {                                  // M1: swap neighbouring modules, or any two
            VI o; for (int i = 0; i < n; i++) if (s.e[i] >= 0) o.push_back(i);
            int a = R(N), b = U() < 0.5 ? (a + 1) % N : R(N); if (a == b) continue;
            swap(s.e[o[a]], s.e[o[b]]); return;
        }
        if (u < 0.65) {                                  // M2: complement a chain of cuts
            int i = R(n); if (s.e[i] >= 0) continue;
            while (i > 0 && s.e[i - 1] < 0) i--;
            for (; i < n && s.e[i] < 0; i++) s.e[i] = -3 - s.e[i];
            return;
        }
        int i = R(n - 1);                                // M3: swap a module with the cut next to it
        if ((s.e[i] >= 0) == (s.e[i + 1] >= 0)) continue;
        swap(s.e[i], s.e[i + 1]);
        bool ok = true; int bal = 0;
        for (int k = 0; k < n && ok; k++) {
            bal += s.e[k] >= 0 ? 1 : -1;
            if (bal < 1) ok = false;
            if (k && s.e[k] < 0 && s.e[k] == s.e[k - 1]) ok = false;
        }
        if (ok) return;
        swap(s.e[i], s.e[i + 1]);
    }
}

// ---------------------------------------------------------------- 2. sequence pair
struct Seq { VI p, q, r; };
Seq seqInit() {
    Seq s; s.p.resize(N); iota(s.p.begin(), s.p.end(), 0); s.q = s.p; s.r.assign(N, 0);
    shuffle(s.p.begin(), s.p.end(), rng); shuffle(s.q.begin(), s.q.end(), rng);
    return s;
}
double seqEval(Seq& s, double f) {
    static VI pos; static V x, y, t; pos.resize(N); x.resize(N); y.resize(N);
    for (int i = 0; i < N; i++) pos[s.q[i]] = i;
    double ext[2] = {0, 0};
    for (int ax = 0; ax < 2; ax++) {                     // longest common subsequence with a Fenwick tree
        t.assign(N + 1, 0);
        for (int k = 0; k < N; k++) {
            int m = s.p[ax ? N - 1 - k : k], i = pos[m]; double v = 0;
            for (int j = i; j > 0; j -= j & -j) v = max(v, t[j]);
            (ax ? y : x)[m] = v; v += ax ? hei(m, s.r[m]) : wid(m, s.r[m]);
            ext[ax] = max(ext[ax], v);
            for (int j = i + 1; j <= N; j += j & -j) t[j] = max(t[j], v);
        }
    }
    static Place P;
    double c = fromPacking(x, y, s.r, ext[0], ext[1], f, P);
    if (areaMode) best.see(Place{x, y, s.r}, c);
    return c;
}
void seqMove(Seq& s, double) {
    double u = U(); int a = R(N), b = R(N);
    if (u < 0.2 || N < 2) { s.r[a] = turn[a] ? R(4) : (s.r[a] + 2) & 3; return; }
    while (a == b) b = R(N);
    auto sw = [&](VI& v) { auto i = find(v.begin(), v.end(), a), j = find(v.begin(), v.end(), b); iter_swap(i, j); };
    auto ins = [&](VI& v) { v.erase(find(v.begin(), v.end(), a)); v.insert(v.begin() + R(N), a); };
    if (u < 0.35) sw(s.p); else if (u < 0.5) sw(s.q); else if (u < 0.7) sw(s.p), sw(s.q);
    else if (u < 0.85) ins(U() < 0.5 ? s.p : s.q);
    else {                                               // put a next to b in both sequences
        for (VI* v : {&s.p, &s.q}) { v->erase(find(v->begin(), v->end(), a)); v->insert(find(v->begin(), v->end(), b) + (U() < 0.5), a); }
    }
}
Seq seqFrom(const Place& P) {                            // relative positions of a (possibly overlapping) placement
    Seq s; s.p.resize(N); iota(s.p.begin(), s.p.end(), 0); s.q = s.p; s.r = P.r;
    sort(s.p.begin(), s.p.end(), [&](int a, int b) { return P.x[a] - P.y[a] < P.x[b] - P.y[b]; });
    sort(s.q.begin(), s.q.end(), [&](int a, int b) { return P.x[a] + P.y[a] < P.x[b] + P.y[b]; });
    return s;
}

// ---------------------------------------------------------------- 3. B*-tree
struct Tree { VI l, r, p, m, o; int root; };             // node arrays, m: module in node, o: turn of module
Tree treeInit() {
    Tree t; t.l.assign(N, -1); t.r = t.p = t.l; t.m.resize(N); iota(t.m.begin(), t.m.end(), 0);
    shuffle(t.m.begin(), t.m.end(), rng); t.o.assign(N, 0); t.root = 0;
    for (int i = 0; i < N; i++) { if (2 * i + 1 < N) t.l[i] = 2 * i + 1, t.p[2 * i + 1] = i; if (2 * i + 2 < N) t.r[i] = 2 * i + 2, t.p[2 * i + 2] = i; }
    return t;
}
double treeEval(Tree& t, double f) {
    static V x, y; x.resize(N); y.resize(N);
    struct Seg { double a, b, h; int nx; };
    static vector<Seg> c; c.clear(); c.push_back({0, 1e12, 0, -1});
    static vector<pair<int, double>> st; st.clear(); st.push_back({t.root, 0.0});
    double pw = 0, ph = 0; static VI prevOf; int hint = 0;
    while (!st.empty()) {
        auto [n, X] = st.back(); st.pop_back();
        int m = t.m[n]; double w = wid(m, t.o[m]), h = hei(m, t.o[m]), e = X + w, top = 0;
        int i = 0; (void)hint;
        while (c[i].b <= X + 1e-9) i = c[i].nx;
        int s = i, last = i;
        for (int j = i; j >= 0 && c[j].a < e - 1e-9; j = c[j].nx) top = max(top, c[j].h), last = j;
        x[m] = X; y[m] = top; pw = max(pw, e); ph = max(ph, top + h);
        Seg S = c[s], E = c[last];
        int nn = c.size();
        if (E.b > e + 1e-9) { c.push_back({e, E.b, E.h, E.nx}); } else nn = E.nx;
        if (S.a < X - 1e-9) { int k = c.size(); c.push_back({X, e, top + h, nn}); c[s].b = X; c[s].nx = k; }
        else c[s] = {X, e, top + h, nn};
        if (t.r[n] >= 0) st.push_back({t.r[n], X});
        if (t.l[n] >= 0) st.push_back({t.l[n], e});
    }
    static Place P;
    double k = fromPacking(x, y, t.o, pw, ph, f, P);
    if (areaMode) best.see(Place{x, y, t.o}, k);
    return k;
}
void treeMove(Tree& t, double) {
    double u = U(); int a = R(N), b = R(N);
    if (u < 0.25 || N < 2) { int m = a; t.o[m] = turn[m] ? R(4) : (t.o[m] + 2) & 3; return; }
    while (a == b) b = R(N);
    if (u < 0.55) { swap(t.m[a], t.m[b]); return; }
    while (t.l[a] >= 0 && t.r[a] >= 0) {                 // take the module down until its node has one child at most
        int k = U() < 0.5 ? t.l[a] : t.r[a];
        swap(t.m[a], t.m[k]); a = k;
    }
    int p = t.p[a], c = t.l[a] >= 0 ? t.l[a] : t.r[a];   // then splice the node out
    if (p < 0 && c < 0) return;
    if (p < 0) t.root = c; else (t.l[p] == a ? t.l[p] : t.r[p]) = c;
    if (c >= 0) t.p[c] = p;
    t.l[a] = t.r[a] = -1;
    do b = R(N); while (b == a);
    int& side = U() < 0.5 ? t.l[b] : t.r[b];
    int kid = side; side = a; t.p[a] = b;
    if (kid >= 0) { (U() < 0.5 ? t.l[a] : t.r[a]) = kid; t.p[kid] = a; }
}

// ---------------------------------------------------------------- 4. annealing on real coordinates (TimberWolf style)
// hard = true is the local search that every algorithm gets at the end: only overlap-free moves
void direct(Place P, double tEnd, bool hard, double hot = 1) {
    double start = now(); double c = cost(P);
    auto over = [&](int m) {
        double s = 0, w = wid(m, P.r[m]), h = hei(m, P.r[m]), x = P.x[m], y = P.y[m];
        for (int j = 0; j < N; j++) {
            double dx = (w + wid(j, P.r[j])) / 2 - fabs(x - P.x[j]), dy = (h + hei(j, P.r[j])) / 2 - fabs(y - P.y[j]);
            if (dx > 1e-6 && dy > 1e-6 && j != m) s += min(dx, dy) * (1 + 0.1 * max(dx, dy));
        }
        return s;
    };
    double ov = 0; for (int i = 0; i < N; i++) { clampIn(P, i); ov += over(i) / 2; } c = cost(P);
    double unit = max(1e-6, c / N), T0 = hard ? unit * 0.02 * hot : unit * 1.0 * hot, T1 = unit * 0.0005, lam = 0, f = 0, T = T0, win = 1;
    if (hard) best.see(P, c);
    for (long it = 0;; it++) {
        if (!(it & 63)) {
            f = (now() - start) / max(1e-3, tEnd - start); if (f >= 1) break;
            T = T0 * pow(T1 / T0, f); win = max(0.01, (hard ? 0.25 : min(1.0, hot)) * pow(1 - f, 1.5));
            lam = unit * (0.05 + 3 * f * f);
            if (!(it & 0xffff)) { c = cost(P); if (!hard) { ov = 0; for (int i = 0; i < N; i++) ov += over(i) / 2; } }
        }
        evals++; did(0.12 + (hard ? 0.0018 : 0.006) * N);
        int a = R(N), b = -1; double xa = P.x[a], ya = P.y[a], xb = 0, yb = 0; int ra = P.r[a], rb = 0;
        double u = U();
        bool two = u < 0.25;
        if (two) { b = R(N); if (b == a) continue; xb = P.x[b]; yb = P.y[b]; rb = P.r[b]; }
        // for the pair: remove the shared nets counted twice by evaluating a then b in turn
        double before = 0, after = 0, o0 = 0, o1 = 0;
        auto local = [&](double& s) {
            s = costOf(P, a);
            if (two) {
                for (int n : modNets[b]) if (!binary_search(modNets[a].begin(), modNets[a].end(), n)) s += netCost(P, n);
                for (int q : modNoise[b]) if (noise[q].a != a && noise[q].b != a) s += noiseCost(P, noise[q]);
            }
        };
        local(before); if (!hard) { o0 = over(a); if (two) o0 += over(b); }
        if (two) {
            P.x[a] = xb; P.y[a] = yb; P.x[b] = xa; P.y[b] = ya;
            if (U() < 0.3) { P.r[a] = turn[a] ? R(4) : (ra + 2) & 3; P.r[b] = turn[b] ? R(4) : (rb + 2) & 3; }
            clampIn(P, a); clampIn(P, b);
        } else if (u < 0.4) { P.r[a] = turn[a] ? R(4) : (ra + 2) & 3; clampIn(P, a); }
        else if (u < 0.55 && !modPins[a].empty()) {      // jump next to a pin it connects to
            int i = modPins[a][R(modPins[a].size())], n = pins[i].net; double px, py, ox, oy;
            if (nw[n] == 0 || netPins[n].size() < 2) continue;
            int j = netPins[n][R(netPins[n].size())]; if (pins[j].m == a) continue;
            at(P, j, px, py); offs(pins[i], P.r[a], ox, oy);
            double s = (wid(a, ra) + hei(a, ra)) * 0.6;
            P.x[a] = px - ox + gauss() * s; P.y[a] = py - oy + gauss() * s; clampIn(P, a);
        } else {
            double sx = win * W, sy = win * H; int k = R(3);
            if (k != 1) P.x[a] += (U() * 2 - 1) * sx; if (k != 2) P.y[a] += (U() * 2 - 1) * sy;
            clampIn(P, a);
        }
        bool ok = true;
        if (hard) {
            if (!inside(P, a) || (two && !inside(P, b))) ok = false;
            for (int j = 0; j < N && ok; j++) { if (j != a && clash(P, a, j)) ok = false; if (two && j != b && ok && clash(P, b, j)) ok = false; }
        } else { o1 = over(a); if (two) o1 += over(b); }
        if (ok) {
            local(after); double d = after - before + lam * (o1 - o0);
            if (d <= 0 || U() < exp(-d / T)) {
                c += after - before; ov += o1 - o0;
                if (hard && c < best.c - 1e-9) best.see(P, c);
                continue;
            }
        }
        P.x[a] = xa; P.y[a] = ya; P.r[a] = ra; if (two) { P.x[b] = xb; P.y[b] = yb; P.r[b] = rb; }
    }
    if (!hard && legalise(P, 6)) best.see(P, cost(P));
    else if (!hard && best.c == INF) best.p = P;
}

// ---------------------------------------------------------------- 5. cluster growth, and 6. a policy learned by trial
// theta: order {tied to placed, tied to open, area}, spot {pull to placed parts, pull to board centre, open nets}
bool grow(const V& th, double jitter, Place& P) {
    P = Place{V(N, W / 2), V(N, H / 2), VI(N, 0)}; VI done; vector<char> in(N, 0);
    static V ar; if (ar.empty()) { double s = 0; for (int i = 0; i < N; i++) s += mw[i] * mh[i]; for (int i = 0; i < N; i++) ar.push_back(mw[i] * mh[i] / s * N); }
    V lox(NN, INF), hix(NN, -INF), loy(NN, INF), hiy(NN, -INF); vector<int> open(NN, 0);
    for (auto& p : pins) if (p.m < 0) { int n = p.net; lox[n] = min(lox[n], p.dx); hix[n] = max(hix[n], p.dx); loy[n] = min(loy[n], p.dy); hiy[n] = max(hiy[n], p.dy); }
        else open[p.net]++;
    double st = max(0.25, min(W, H) / 120), cx = W / 2, cy = H / 2, sm = 0;
    V jit(N); for (auto& j : jit) j = gauss() * jitter;
    for (int k = 0; k < N; k++) {
        int m = -1; double bs = -INF;
        for (int i = 0; i < N; i++) if (!in[i]) {
            double a = 0, b = 0;
            for (int n : modNets[i]) { if (nw[n] == 0) continue; double w = nw[n] / max<size_t>(1, netPins[n].size() - 1); (lox[n] < INF ? a : b) += w; }
            double s = th[0] * a - th[1] * b + th[2] * ar[i] + jit[i]; if (s > bs) bs = s, m = i;
        }
        double bc = INF, bx = 0, by = 0; int br = -1;
        for (int r = 0; r < 4; r++) {
            if (!turn[m] && (r & 1)) continue;
            static Map M[2]; double w = wid(m, r), h = hei(m, r); Map& Q = M[r & 1];
            if (r < 2) Q.build(P, done, w, h, st); 
            if (!Q.nx) continue;
            static V fx, fy; fx.assign(Q.nx, 0); fy.assign(Q.ny, 0);
            for (int i : modPins[m]) {
                int n = pins[i].net; if (nw[n] == 0) continue; double ox, oy; offs(pins[i], r, ox, oy);
                double wgt = nw[n], a = lox[n], b = hix[n], c = loy[n], d = hiy[n];
                if (a == INF) { a = b = W / 2; c = d = H / 2; wgt *= 0.3 * th[5]; if (wgt == 0) continue; }
                for (int j = 0; j < Q.nx; j++) { double v = Q.X(j, w) + ox; fx[j] += wgt * (max(0.0, a - v) + max(0.0, v - b)); }
                for (int j = 0; j < Q.ny; j++) { double v = Q.Y(j, h) + oy; fy[j] += wgt * (max(0.0, c - v) + max(0.0, v - d)); }
            }
            for (int j = 0; j < Q.nx; j++) { double v = Q.X(j, w); fx[j] += th[3] * fabs(v - cx) + th[4] * fabs(v - W / 2); }
            for (int j = 0; j < Q.ny; j++) { double v = Q.Y(j, h); fy[j] += th[3] * fabs(v - cy) + th[4] * fabs(v - H / 2); }
            for (int j = 0; j < Q.ny; j++) for (int i = 0; i < Q.nx; i++) if (Q.free_[j * Q.nx + i] && fx[i] + fy[j] < bc)
                bc = fx[i] + fy[j], bx = Q.X(i, w), by = Q.Y(j, h), br = r;
        }
        if (br < 0) return false;
        P.x[m] = bx; P.y[m] = by; P.r[m] = br; in[m] = 1; done.push_back(m);
        cx = (cx * sm + bx * ar[m]) / (sm + ar[m]); cy = (cy * sm + by * ar[m]) / (sm + ar[m]); sm += ar[m];
        for (int i : modPins[m]) { double x, y; at(P, i, x, y); int n = pins[i].net; lox[n] = min(lox[n], x); hix[n] = max(hix[n], x); loy[n] = min(loy[n], y); hiy[n] = max(hiy[n], y); }
    }
    evals++; return true;
}
void clusterGrowth(double tEnd) {
    Place P; bool first = true;
    while (now() < tEnd || first) { if (grow({1, 0.5, 0.2, 0.05, 0, 0}, first ? 0 : 0.5, P)) best.see(P, cost(P)); first = false; if (now() > tEnd * 3) break; }
}
void policySearch(double tEnd) {                         // cross-entropy method: sample policies, keep the best fifth
    V mu = {1, 0.5, 0.2, 0.05, 0.02, 0.3}, sd = {0.7, 0.5, 0.7, 0.15, 0.1, 0.5}; Place P;
    while (now() < tEnd) {
        vector<pair<double, V>> pop;
        for (int i = 0; i < 24 && now() < tEnd; i++) {
            V t(6); for (int k = 0; k < 6; k++) { t[k] = mu[k] + sd[k] * gauss(); if (k == 3 || k == 5) t[k] = max(0.0, t[k]); }
            double c = INF; if (grow(t, 0.15, P)) { c = cost(P); best.see(P, c); }
            pop.push_back({c, t});
        }
        if (pop.size() < 24) break;
        sort(pop.begin(), pop.end(), [](auto& a, auto& b) { return a.first < b.first; });
        for (int k = 0; k < 6; k++) {
            double m = 0, v = 0; for (int i = 0; i < 5; i++) m += pop[i].second[k] / 5; for (int i = 0; i < 5; i++) v += pow(pop[i].second[k] - m, 2) / 5;
            mu[k] = 0.3 * mu[k] + 0.7 * m; sd[k] = 0.3 * sd[k] + 0.7 * sqrt(v) + 0.01;
        }
    }
}

// ---------------------------------------------------------------- 7. genetic algorithm on sequence pairs
void genetic(double tEnd) {
    const int K = 48; vector<pair<double, Seq>> pop;
    for (int i = 0; i < K; i++) { Seq s = seqInit(); for (int m = 0; m < N; m++) s.r[m] = turn[m] ? R(4) : 2 * R(2); double c = seqEval(s, 1); pop.push_back({c, s}); }
    auto pick = [&]() { int a = R(K), b = R(K); return pop[a].first < pop[b].first ? a : b; };
    auto ox = [&](const VI& a, const VI& b) {            // order crossover
        int i = R(N), j = R(N); if (i > j) swap(i, j); VI c(N, -1); vector<char> u(N, 0);
        for (int k = i; k <= j; k++) c[k] = a[k], u[a[k]] = 1;
        int p = 0; for (int g : b) if (!u[g]) { while (c[p] >= 0) p++; c[p] = g; }
        return c;
    };
    while (now() < tEnd) {
        Seq a = pop[pick()].second; const Seq& b = pop[pick()].second;
        if (U() < 0.6) { Seq c; c.p = ox(a.p, b.p); c.q = ox(a.q, b.q); c.r = a.r; for (int m = 0; m < N; m++) if (U() < 0.5) c.r[m] = b.r[m]; a = c; }
        int k = 1 + R(3); while (k--) seqMove(a, 0);
        double c = seqEval(a, 1); evals++;
        int w = 0; for (int i = 1; i < K; i++) if (pop[i].first > pop[w].first) w = i;
        if (c < pop[w].first) { bool dup = false; for (auto& q : pop) if (fabs(q.first - c) < 1e-9) dup = true; if (!dup) pop[w] = {c, a}; }
    }
}

// ---------------------------------------------------------------- 8. recursive min-cut bisection (Fiduccia-Mattheyses)
void finish(Place P) {
    for (int i = 0; i < N; i++) clampIn(P, i);
    orient(P); evals++;
    if (legalise(P, 3)) best.see(P, cost(P));
    else if (best.c == INF) best.p = P;
}
void minCut(double tEnd) {
    auto bis = [&](auto&& self, Place& P, VI v, double x0, double y0, double x1, double y1) -> void {
        for (int m : v) P.x[m] = (x0 + x1) / 2, P.y[m] = (y0 + y1) / 2;
        if (v.size() <= 1) return;
        bool vert = x1 - x0 >= y1 - y0; double mid = vert ? (x0 + x1) / 2 : (y0 + y1) / 2, A = 0, big = 0;
        for (int m : v) A += mw[m] * mh[m], big = max(big, mw[m] * mh[m]);
        shuffle(v.begin(), v.end(), rng); vector<signed char> side(N, -1); double a0 = 0;
        for (int m : v) { side[m] = a0 < A / 2 ? 0 : 1; if (!side[m]) a0 += mw[m] * mh[m]; }
        VI nets; for (int m : v) nets.insert(nets.end(), modNets[m].begin(), modNets[m].end());
        sort(nets.begin(), nets.end()); nets.erase(unique(nets.begin(), nets.end()), nets.end());
        static vector<array<int, 2>> cnt; cnt.assign(NN, {0, 0});
        for (int n : nets) for (int i : netPins[n]) {    // terminal propagation: outside pins pull to the nearer half
            int m = pins[i].m; if (m >= 0 && side[m] >= 0) cnt[n][side[m]]++;
            else { double x, y; at(P, i, x, y); double q = vert ? x : y; cnt[n][q > mid]++; }
        }
        static vector<int> own; own.assign(NN, 0);
        double tol = max(A * 0.08, big * 0.6);
        for (int pass = 0; pass < 6; pass++) {
            vector<char> lock(N, 0); VI seq; double g = 0, bg = 1e-9; int bk = 0;
            for (size_t k = 0; k < v.size(); k++) {
                int bm = -1; double bb = -INF;
                for (int m : v) if (!lock[m]) {
                    double ar = mw[m] * mh[m], na = a0 + (side[m] ? ar : -ar); if (fabs(na - A / 2) > tol && fabs(na - A / 2) > fabs(a0 - A / 2)) continue;
                    for (int i : modPins[m]) own[pins[i].net]++;
                    double s = 0; int f = side[m];
                    for (int n : modNets[m]) { if (cnt[n][f] == own[n] && cnt[n][!f]) s += nw[n]; if (!cnt[n][!f] && cnt[n][f] > own[n]) s -= nw[n]; }
                    for (int i : modPins[m]) own[pins[i].net] = 0;
                    if (s > bb) bb = s, bm = m;
                }
                if (bm < 0) break;
                int f = side[bm]; for (int i : modPins[bm]) cnt[pins[i].net][f]--, cnt[pins[i].net][!f]++;
                a0 += f ? mw[bm] * mh[bm] : -mw[bm] * mh[bm]; side[bm] = !f; lock[bm] = 1; seq.push_back(bm); g += bb;
                if (g > bg && fabs(a0 - A / 2) <= tol) bg = g, bk = seq.size();
            }
            for (int k = seq.size() - 1; k >= bk; k--) { int m = seq[k], f = side[m]; for (int i : modPins[m]) cnt[pins[i].net][f]--, cnt[pins[i].net][!f]++; a0 += f ? mw[m] * mh[m] : -mw[m] * mh[m]; side[m] = !f; }
            if (!bk) break;
        }
        VI a, b; for (int m : v) (side[m] ? b : a).push_back(m);
        if (a.empty() || b.empty()) { a.assign(v.begin(), v.begin() + v.size() / 2); b.assign(v.begin() + v.size() / 2, v.end()); a0 = 0; for (int m : a) a0 += mw[m] * mh[m]; }
        double f = min(0.9, max(0.1, a0 / A));
        if (vert) { double c = x0 + f * (x1 - x0); for (int m : b) P.x[m] = (c + x1) / 2; self(self, P, a, x0, y0, c, y1); self(self, P, b, c, y0, x1, y1); }
        else { double c = y0 + f * (y1 - y0); for (int m : b) P.y[m] = (c + y1) / 2; self(self, P, a, x0, y0, x1, c); self(self, P, b, x0, c, x1, y1); }
    };
    do { Place P{V(N, W / 2), V(N, H / 2), VI(N, 0)}; VI v(N); iota(v.begin(), v.end(), 0); bis(bis, P, v, 0, 0, W, H); finish(P); } while (now() < tEnd);
}

// ---------------------------------------------------------------- 9. quadratic (force-directed) placement with spreading
void spread(Place& P, VI v, double x0, double y0, double x1, double y1) {   // cut by position so that area fits on each side
    if (v.empty()) return;
    if (v.size() == 1) { int m = v[0]; double w = wid(m, P.r[m]) / 2, h = hei(m, P.r[m]) / 2;
        P.x[m] = x1 - x0 > 2 * w ? min(max(P.x[m], x0 + w), x1 - w) : (x0 + x1) / 2; P.y[m] = y1 - y0 > 2 * h ? min(max(P.y[m], y0 + h), y1 - h) : (y0 + y1) / 2; return; }
    bool vert = x1 - x0 >= y1 - y0; V& q = vert ? P.x : P.y;
    sort(v.begin(), v.end(), [&](int a, int b) { return q[a] < q[b]; });
    double A = 0, a = 0; for (int m : v) A += mw[m] * mh[m];
    size_t k = 0; while (k < v.size() - 1 && (a < A / 2 || !k)) a += mw[v[k]] * mh[v[k]], k++;
    VI l(v.begin(), v.begin() + k), r(v.begin() + k, v.end());
    double lo = vert ? x0 : y0, hi = vert ? x1 : y1, c = (q[v[k - 1]] + q[v[k]]) / 2, area = (x1 - x0) * (y1 - y0), use = min(0.95, max(A / area, 0.8));
    double cmin = lo + (hi - lo) * a / area / use, cmax = hi - (hi - lo) * (A - a) / area / use;
    if (cmin > cmax) c = lo + (hi - lo) * a / A; else c = min(max(c, cmin), cmax);
    if (vert) { spread(P, l, x0, y0, c, y1); spread(P, r, c, y0, x1, y1); } else { spread(P, l, x0, y0, x1, c); spread(P, r, x0, c, x1, y1); }
}
void quadratic(double tEnd) {
    do {
        Place P = randomPlace(); for (int i = 0; i < N; i++) P.x[i] = W / 2 + gauss() * W * 0.05, P.y[i] = H / 2 + gauss() * H * 0.05;
        Place T = P; double base = 0.005 * exp(gauss() * 0.7);
        for (int it = 0; it < 45; it++) {
            for (int ax = 0; ax < 2; ax++) {
                V& X = ax ? P.y : P.x; V dg(N, 1e-6), b(N, 0); for (int i = 0; i < N; i++) b[i] = 1e-6 * X[i];
                vector<array<double, 3>> e;
                auto link = [&](int i, int j, double w) {
                    double xi, yi, xj, yj; at(P, i, xi, yi); at(P, j, xj, yj); double pi = ax ? yi : xi, pj = ax ? yj : xj;
                    int a = pins[i].m, c = pins[j].m; if (a == c) return; w /= max(0.5, fabs(pi - pj));
                    double oa = a < 0 ? pi : pi - X[a], oc = c < 0 ? pj : pj - X[c];
                    if (a >= 0) { dg[a] += w; b[a] += w * ((c < 0 ? pj : oc) - oa); }
                    if (c >= 0) { dg[c] += w; b[c] += w * ((a < 0 ? pi : oa) - oc); }
                    if (a >= 0 && c >= 0) e.push_back({double(a), double(c), w});
                };
                for (int n = 0; n < NN; n++) {           // bound-to-bound net model
                    auto& q = netPins[n]; if (nw[n] == 0 || q.size() < 2) continue; int lo = q[0], hi = q[0]; double a = INF, z = -INF;
                    for (int i : q) { double x, y; at(P, i, x, y); double v = ax ? y : x; if (v < a) a = v, lo = i; if (v >= z) z = v, hi = i; }
                    double w = nw[n] * 2 / (q.size() - 1); if (lo != hi) link(lo, hi, w);
                    for (int i : q) if (i != lo && i != hi) link(i, lo, w), link(i, hi, w);
                }
                if (it) for (int i = 0; i < N; i++) { double t = ax ? T.y[i] : T.x[i], w = base * it * it / max(0.5, fabs(t - X[i])) * 3; dg[i] += w; b[i] += w * t; }
                V r(N), p, z(N), Ap(N); auto mul = [&](const V& v) { for (int i = 0; i < N; i++) Ap[i] = dg[i] * v[i]; for (auto& q : e) { int i = q[0], j = q[1]; Ap[i] -= q[2] * v[j]; Ap[j] -= q[2] * v[i]; } };
                mul(X); double rz = 0; for (int i = 0; i < N; i++) r[i] = b[i] - Ap[i], z[i] = r[i] / dg[i], rz += r[i] * z[i]; p = z;
                for (int k = 0; k < 100 && rz > 1e-8; k++) { mul(p); double pa = 0; for (int i = 0; i < N; i++) pa += p[i] * Ap[i]; double al = rz / pa, nz = 0; for (int i = 0; i < N; i++) { X[i] += al * p[i]; r[i] -= al * Ap[i]; z[i] = r[i] / dg[i]; nz += r[i] * z[i]; } for (int i = 0; i < N; i++) p[i] = z[i] + nz / rz * p[i]; rz = nz; }
            }
            if (it % 5 == 4) orient(P, 1);
            T = P; VI v(N); iota(v.begin(), v.end(), 0); spread(T, v, 0, 0, W, H);
        }
        finish(T); if (now() < tEnd) finish(P);
    } while (now() < tEnd);
}

// ---------------------------------------------------------------- 10. electrostatic analytical placement (ePlace family)
void electro(double tEnd, bool once = false) {
    const int M = 32; double bx = W / M, by = H / M; static double C[M][M], Sn[M][M];
    for (int u = 0; u < M; u++) for (int i = 0; i < M; i++) C[u][i] = cos(PI * u * (i + .5) / M), Sn[u][i] = sin(PI * u * (i + .5) / M);
    double A = 0; for (int i = 0; i < N; i++) A += mw[i] * mh[i];
    do {
        double target = min(1.0, max(A / (W * H) * 1.08, 0.75 + 0.25 * U())), fill = max(0.0, W * H * target - A); double fs = sqrt(A / N); int F = min(600, int(fill / fs / fs)); fs = F ? sqrt(fill / F) : 0;
        int K = N + F; V x(K), y(K), w(K), h(K); Place P = randomPlace();
        for (int i = 0; i < K; i++) { if (i < N) x[i] = W / 2 + gauss() * W * .08, y[i] = H / 2 + gauss() * H * .08; else x[i] = U() * W, y[i] = U() * H, w[i] = h[i] = fs; }
        V m1(2 * K, 0), m2(2 * K, 0); double lam = 0, gam = 0; double ovf = 1; bool stop = false;
        for (int it = 1; it <= 700; it++) {
            did(330 + 0.35 * N);
            for (int i = 0; i < N; i++) w[i] = wid(i, P.r[i]), h[i] = hei(i, P.r[i]), P.x[i] = x[i], P.y[i] = y[i];
            if (it % 40 == 0 && ovf > 0.15) { orient(P, 1); for (int i = 0; i < N; i++) w[i] = wid(i, P.r[i]), h[i] = hei(i, P.r[i]); }
            static double rho[M][M], mv[M][M], t[M][M], a[M][M], ex[M][M], ey[M][M]; memset(rho, 0, sizeof rho); memset(mv, 0, sizeof mv);
            auto cells = [&](int i, auto fn) {
                double ww = max(w[i], bx), hh = max(h[i], by), s = w[i] * h[i] / (ww * hh);
                double l = x[i] - ww / 2, r = l + ww, lo = y[i] - hh / 2, hi = lo + hh;
                for (int p = max(0, int(l / bx)); p < M && p * bx < r; p++) { double ox = min(r, (p + 1) * bx) - max(l, p * bx); if (ox <= 0) continue;
                    for (int q = max(0, int(lo / by)); q < M && q * by < hi; q++) { double oy = min(hi, (q + 1) * by) - max(lo, q * by); if (oy > 0) fn(p, q, ox * oy * s); } }
            };
            for (int i = 0; i < K; i++) cells(i, [&](int p, int q, double z) { rho[p][q] += z / (bx * by); if (i < N) mv[p][q] += z / (bx * by); });
            ovf = 0; for (auto& r : mv) for (double z : r) ovf += max(0.0, z - 1) * bx * by / A;
            if (ovf < 0.06 && it > 60) { stop = true; }
            // spectral solution of Poisson's equation
            for (int u = 0; u < M; u++) for (int q = 0; q < M; q++) { double s = 0; for (int p = 0; p < M; p++) s += C[u][p] * rho[p][q]; t[u][q] = s; }
            for (int u = 0; u < M; u++) for (int v = 0; v < M; v++) { double s = 0; for (int q = 0; q < M; q++) s += C[v][q] * t[u][q]; a[u][v] = s * (u ? 2. : 1.) * (v ? 2. : 1.) / (M * M); }
            auto field = [&](double (*Cu)[M], double (*Cv)[M], bool dx, double (*E)[M]) {
                static double z[M][M];
                for (int u = 0; u < M; u++) for (int q = 0; q < M; q++) { double s = 0; for (int v = 0; v < M; v++) { if (!u && !v) continue; double wu = PI * u / W, wv = PI * v / H; s += a[u][v] * (dx ? wu : wv) / (wu * wu + wv * wv) * Cv[v][q]; } z[u][q] = s; }
                for (int p = 0; p < M; p++) for (int q = 0; q < M; q++) { double s = 0; for (int u = 0; u < M; u++) s += Cu[u][p] * z[u][q]; E[p][q] = s; }
            };
            field(Sn, C, true, ex); field(C, Sn, false, ey);
            V gx(K, 0), gy(K, 0), dx(K, 0), dy(K, 0); gam = (bx + by) / 2 * (0.5 + 8 * min(1.0, ovf));
            for (int n = 0; n < NN; n++) {               // weighted-average wirelength gradient
                auto& q = netPins[n]; if (nw[n] == 0 || q.size() < 2) continue; static V c; c.resize(q.size());
                for (int ax = 0; ax < 2; ax++) {
                    double hi = -INF, lo = INF; for (size_t i = 0; i < q.size(); i++) { double X, Y; at(P, q[i], X, Y); c[i] = ax ? Y : X; hi = max(hi, c[i]); lo = min(lo, c[i]); }
                    double s1 = 0, x1 = 0, s2 = 0, x2 = 0; for (double v : c) { double e = exp((v - hi) / gam), f = exp((lo - v) / gam); s1 += e; x1 += v * e; s2 += f; x2 += v * f; }
                    for (size_t i = 0; i < q.size(); i++) { int m = pins[q[i]].m; if (m < 0) continue; double v = c[i], e = exp((v - hi) / gam), f = exp((lo - v) / gam);
                        double g = e / s1 * (1 + (v - x1 / s1) / gam) - f / s2 * (1 - (v - x2 / s2) / gam); (ax ? gy : gx)[m] += nw[n] * g; }
                }
            }
            for (auto& q : noise) { double X = P.x[q.a] - P.x[q.b], Y = P.y[q.a] - P.y[q.b], d = max(0.1, hypot(X, Y)); if (d < q.d) { double g = -2 * q.w * (1 - d / q.d) / q.d / d; gx[q.a] += g * X; gx[q.b] -= g * X; gy[q.a] += g * Y; gy[q.b] -= g * Y; } }
            double sw = 0, sd = 0; for (int i = 0; i < K; i++) { cells(i, [&](int p, int q, double z) { dx[i] -= z * ex[p][q]; dy[i] -= z * ey[p][q]; }); if (i < N) sw += fabs(gx[i]) + fabs(gy[i]), sd += fabs(dx[i]) + fabs(dy[i]); }
            if (it == 1) lam = 0.05 * sw / max(1e-9, sd); else lam *= ovf > 0.06 ? 1.02 : 1.0;
            double lr = 0.35 * (bx + by) / 2 * (it < 400 ? 1 : 0.5);
            for (int i = 0; i < K; i++) for (int ax = 0; ax < 2; ax++) {
                double g = (ax ? gy : gx)[i] + lam * (ax ? dy : dx)[i]; double pre = i < N ? max(1.0, modPins[i].size() + lam * w[i] * h[i]) : max(1e-9, lam * w[i] * h[i]); g /= pre;
                double &a1 = m1[2 * i + ax], &a2 = m2[2 * i + ax]; a1 = .9 * a1 + .1 * g; a2 = .99 * a2 + .01 * g * g;
                double s = lr * (a1 / (1 - pow(.9, it))) / (sqrt(a2 / (1 - pow(.99, it))) + 1e-12); (ax ? y : x)[i] -= s;
                double L = ax ? H : W, z = (ax ? h : w)[i] / 2; double& v = (ax ? y : x)[i]; v = 2 * z > L ? L / 2 : min(max(v, z), L - z);
            }
            if (stop) break;
            if (!once && !(it & 15) && now() > tEnd) break;
        }
        for (int i = 0; i < N; i++) P.x[i] = x[i], P.y[i] = y[i];
        finish(P);
    } while (!once && now() < tEnd);
}

// ----------------------------------------------------------------
void sa(const string& a, double tEnd, double hot = 1) {
    if (a == "slicing") anneal(sliceInit(), sliceEval, sliceMove, tEnd, hot);
    if (a == "seqpair") anneal(seqInit(), seqEval, seqMove, tEnd, hot);
    if (a == "bstar") anneal(treeInit(), treeEval, treeMove, tEnd, hot);
}
// ---------------------------------------------------------------- 11. several starts, each judged after its own local search
void multiStart(double T) {
    Best top; bool few = N <= 40;                        // few big blocks: packing is the hard part, so every other start is a B*-tree
    for (int k = 0; now() < T * 0.75; k++) {
        best = Best();
        if (few && k % 2 == 0) sa("bstar", now() + T * 0.15); else electro(0, true);
        if (best.c < INF) direct(best.p, now() + T * (few ? 0.03 : 0.07), true);
        if (best.c < top.c || top.p.x.empty()) top = best;
    }
    best = top;
}

int main(int argc, char** argv) {
    if (argc > 5 && !strcmp(argv[5], "repeat")) { work = 0; argc = 5; }
    if (argc < 5) { fprintf(stderr, "usage: placer PROBLEM ALGORITHM SECONDS SEED [area]\n"); return 2; }
    ifstream f(argv[1]); string alg = argv[2]; double T = atof(argv[3]); rng.seed(atoi(argv[4])); areaMode = argc > 5;
    int np, nq; f >> W >> H >> N >> NN >> np >> nq;
    mw.resize(N); mh.resize(N); turn.resize(N); nw.resize(NN); netPins.resize(NN); modPins.resize(N); modNets.resize(N); modNoise.resize(N);
    for (int i = 0; i < N; i++) f >> mw[i] >> mh[i] >> turn[i];
    for (auto& w : nw) f >> w;
    for (int i = 0; i < np; i++) { Pin p; f >> p.m >> p.dx >> p.dy >> p.net; pins.push_back(p); netPins[p.net].push_back(i); if (p.m >= 0) { modPins[p.m].push_back(i); modNets[p.m].push_back(p.net); } }
    for (auto& v : modNets) { sort(v.begin(), v.end()); v.erase(unique(v.begin(), v.end()), v.end()); }
    for (int i = 0; i < nq; i++) { Noise q; f >> q.a >> q.b >> q.d >> q.w; noise.push_back(q); modNoise[q.a].push_back(i); modNoise[q.b].push_back(i); }
    if (!f) { fprintf(stderr, "bad problem file\n"); return 2; }
    t0 = Clock::now(); double tg = areaMode ? T : T * 0.8;    // the last fifth of the time is the shared local search
    if (alg == "slicing" || alg == "seqpair" || alg == "bstar") sa(alg, tg);
    else if (alg == "coord") direct(randomPlace(), tg, false);
    else if (alg == "cluster") clusterGrowth(tg);
    else if (alg == "policy") policySearch(tg);
    else if (alg == "genetic") genetic(tg);
    else if (alg == "mincut") minCut(tg);
    else if (alg == "quadratic") quadratic(tg);
    else if (alg == "electro") electro(tg);
    else if (alg == "hybrid") multiStart(T);
    else if (alg == "given") { Place P{V(N), V(N), VI(N)}; for (int i = 0; i < N; i++) cin >> P.x[i] >> P.y[i] >> P.r[i]; best.p = P; if (legal(P)) best.c = cost(P); }
    else { fprintf(stderr, "unknown algorithm\n"); return 2; }
    double raw = best.c, rawT = now(); bool repaired = false;
    if (!areaMode) {
        if (best.c == INF) {                             // no legal result: repair through a sequence pair
            repaired = true; if (best.p.x.empty()) best.p = randomPlace(); Seq s = seqFrom(best.p); anneal(s, seqEval, seqMove, T * 0.9, 0.05);
        }
        if (best.c < INF) direct(best.p, T, true);
    }
    bool ok = areaMode || (best.c < INF && legal(best.p));
    double w = areaMode ? 0 : best.p.x.empty() ? 0 : wire(best.p);
    fprintf(stderr, "{\"algorithm\":\"%s\",\"legal\":%s,\"repaired\":%s,\"raw\":%.4f,\"cost\":%.4f,\"wire\":%.4f,\"evals\":%ld,\"raw_s\":%.2f,\"seconds\":%.2f}\n",
            alg.c_str(), ok ? "true" : "false", repaired ? "true" : "false", raw < INF ? raw : -1, best.c < INF ? best.c : -1, w, evals, rawT, now());
    if (!best.p.x.empty()) for (int i = 0; i < N; i++) printf("%.4f %.4f %d\n", best.p.x[i], best.p.y[i], best.p.r[i]);
    return ok ? 0 : 1;
}
