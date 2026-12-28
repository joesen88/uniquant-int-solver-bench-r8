#include <stdint.h>
#include <math.h>

/* Exakter Integer-Schritt (253/512 Ledger, int64 + __int128) */
int64_t step_int64(int n, int steps, int64_t *vol, int64_t *flow, int64_t *rem, const int64_t *zb) {
    const int64_t DT_NUM = 253;
    const int64_t SCALE = 1LL << 24;
    int64_t boundary_delta = 0;

    for (int s = 1; s <= steps; ++s) {
        int64_t sea = (int64_t)(2.0 * (double)SCALE * sin(2.0 * 3.141592653589793 * s / 256.0));
        for (int f = 0; f < n; ++f) {
            int64_t left = (f == 0) ? (10000 * SCALE + sea * 200) : (zb[f - 1] + (vol[f - 1] >> 7));
            int64_t right = zb[f] + (vol[f] >> 7);
            int64_t qn = flow[f] + ((left - right) >> 2);
            flow[f] = (qn * 15) >> 4;
        }
        flow[n] = -16 * SCALE;

        int64_t prev_tr = 0;
        for (int f = 0; f <= n; ++f) {
            __int128 acc = (__int128)flow[f] * DT_NUM + rem[f];
            int64_t tr = (int64_t)(acc / 512);
            rem[f] = (int64_t)(acc - (__int128)tr * 512);
            if (f > 0) {
                vol[f - 1] += prev_tr - tr;
            }
            if (f == 0) boundary_delta += tr;
            if (f == n) boundary_delta -= tr;
            prev_tr = tr;
        }
    }
    return boundary_delta;
}

/* Identischer Schritt in IEEE-754 float64 (konservative Flussform) */
double step_fp64(int n, int steps, double *vol, double *flow, const double *zb) {
    const double dt = 253.0 / 512.0;
    double boundary_delta = 0.0;

    for (int s = 1; s <= steps; ++s) {
        double sea = 2.0 * sin(2.0 * 3.141592653589793 * s / 256.0);
        for (int f = 0; f < n; ++f) {
            double left = (f == 0) ? (10000.0 + sea * 200.0) : (zb[f - 1] + vol[f - 1] / 128.0);
            double right = zb[f] + vol[f] / 128.0;
            flow[f] = (flow[f] + 0.25 * (left - right)) * (15.0 / 16.0);
        }
        flow[n] = -16.0;

        for (int i = 0; i < n; ++i) {
            vol[i] += dt * (flow[i] - flow[i + 1]);
        }
        boundary_delta += dt * (flow[0] - flow[n]);
    }
    return boundary_delta;
}
