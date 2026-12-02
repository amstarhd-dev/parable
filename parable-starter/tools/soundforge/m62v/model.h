#pragma once

#ifndef M62V_MAX_ITERATIONS
#define M62V_MAX_ITERATIONS 8
#endif

// All external units are volts. Internal branch currents and Jacobian entries
// are scaled by 1e6. The generated network retains the schematic's capacitors.
template <typename T>
class M62V {
    static T absolute(T x) { return x < T(0) ? -x : x; }
    static T maximum(T a, T b) { return a < b ? b : a; }
    static T minimum(T a, T b) { return a < b ? a : b; }
    static T root(T value) {
        if constexpr (sizeof(T) == sizeof(float))
            return __builtin_sqrtf(value);
        else
            return __builtin_sqrt(value);
    }

    // Centred range reduction followed by a degree-6 Taylor polynomial.
    // The limit keeps even an unconverged Newton trial finite.
    static T exponential(T x) {
        if (!(x > T(-40)))
            return T(0);
        x = minimum(x, T(48));
        const T z = x * T(1.4426950408889634);
        const int exponent = int(z + (z < T(0) ? T(-.5) : T(.5)));
        const T t = x - T(exponent) * T(.6931471805599453);
        const T p = T(1) + t * (T(1) + t * (T(.5) + t * (T(1./6) + t *
                    (T(1./24) + t * (T(1./120) + t * T(1./720))))));
        T scale;
        if constexpr (sizeof(T) == sizeof(float)) {
            const unsigned bits = unsigned(exponent + 127) << 23;
            __builtin_memcpy(&scale, &bits, sizeof(scale));
        } else {
            const unsigned long long bits = static_cast<unsigned long long>(exponent + 1023) << 52;
            __builtin_memcpy(&scale, &bits, sizeof(scale));
        }
        return p * scale;
    }

    struct Bjt {
        T it, ibe, ibc;
        T de, dc, gbe, gbc;
    };

    template <bool Pnp>
    static Bjt bjt(T vbe, T vbc) {
        constexpr T invt = T(1 / .0258649258);
        constexpr T sign = Pnp ? T(-1) : T(1);
        constexpr T sat = Pnp ? T(8e-9) : T(6e-9);
        constexpr T bf = Pnp ? T(120) : T(600);
        constexpr T br = Pnp ? T(3) : T(4);
        constexpr T invva = Pnp ? T(1./45) : T(1./80);
        constexpr T invik = Pnp ? T(1./20000) : T(1./30000);
        vbc *= sign;
        const T ef = sat * exponential(sign * vbe * invt);
        const T er = sat * exponential(vbc * invt);
        const T transport = ef - er;
        const T gf = ef * invt;
        const T gr = er * invt;
        const T qroot = root(T(1) + T(4) * ef * invik);
        const T invq = T(2) / (T(1) + qroot);
        const T early = T(1) - vbc * invva;
        const T scale = early * invq;
        return {sign * transport * scale, sign * (ef - sat) / bf, sign * (er - sat) / br,
                scale * (gf - transport * gf * invik * invq / qroot),
                -gr * scale - transport * invq * invva, gf / bf, gr / br};
    }

    struct Fet {
        T ids, igd, igs;
        T dd, ds, dg, ggd, ggs;
    };

    static Fet fet(T vds, T vgs, T vgd) {
        constexpr T invt = T(1 / .0258649258);
        const T ed = T(1e-8) * exponential(vgd * invt);
        const T es = T(1e-8) * exponential(vgs * invt);
        const T positive = vds < T(0) ? T(-1) : T(1);
        const T vd = vds * positive;
        const T over = maximum(T(0), (vds < T(0) ? vgd : vgs) + T(2));
        const T triode = minimum(vd, over);
        const T strength = T(1000) * triode * (T(2) * over - triode);
        const T length = T(1) + T(.005) * vd;
        const T dd = T(.005) * strength + T(2000) * length * (over - triode);
        const T dg = T(2000) * length * triode;
        return {positive * length * strength, ed - T(1e-8), es - T(1e-8),
                dd + (positive < T(0) ? dg : T(0)), -dd - (positive > T(0) ? dg : T(0)),
                positive * dg, ed * invt, es * invt};
    }

#include "network.inc"

    T v[Nodes]{};
    T cv[Capacitors]{};
    T ci[Capacitors]{};
#ifdef M62V_PREDICT
    T velocity[Nodes]{};
#endif

public:
    unsigned iterations = 0;
    unsigned unsettled = 0;
    unsigned rejected = 0;

    struct Ports {
        T mic, aux, control, q4c, q8c;
    };

    void reset() {
        iterations = unsettled = rejected = 0;
        for (unsigned i = 0; i < Nodes; ++i) {
            v[i] = Initial[i];
#ifdef M62V_PREDICT
            velocity[i] = T(0);
#endif
        }
        updateCaps(T(0), true);
    }

    Ports tick(T source) {
        if (!__builtin_isfinite(source))
            source = T(0);
        source = maximum(T(-2), minimum(source, T(2)));
        T previous[Nodes];
        for (unsigned i = 0; i < Nodes; ++i)
            previous[i] = v[i];
#ifdef M62V_PREDICT
        // Extrapolate the previous displacement, with a forward-junction
        // limit to prevent the initial guess from jumping into deep saturation.
        const T predicted = forwardJunctionStep(velocity);
        const T scale = predicted > T(.045) ? T(.045) / predicted : T(1);
        for (unsigned i = 0; i < Nodes; ++i)
            v[i] += velocity[i] * scale;
#endif

        T movement = T(0);
        unsigned pass = 0;
        T m[Matrix];
        bool valid = true;
#ifdef M62V_REUSE_FACTORS
        bool reuse = false;
#endif
        for (; pass < M62V_MAX_ITERATIONS; ++pass) {
            T r[Nodes];
#ifdef M62V_REUSE_FACTORS
            if (reuse) {
                stampSystem<false>(source, m, r);
            } else
#endif
            {
                stampSystem<true>(source, m, r);
                factor(m);
            }
            solve(m, r);
#if defined(M62V_PREDICT) || defined(M62V_FORWARD_LIMIT)
            const T span = forwardJunctionStep(r);
#else
            const T span = limitJunctionStep(r);
#endif
            T damping = span > T(.12) ? T(.12) / span : T(1);
#ifdef M62V_FORWARD_LIMIT
            T displacement = T(0);
            for (unsigned i = 0; i < Nodes; ++i)
                displacement = maximum(displacement, absolute(r[i]));
            if (displacement > T(1))
                damping = minimum(damping, T(1) / displacement);
#endif
            movement = T(0);
            for (unsigned i = 0; i < Nodes; ++i) {
                const T delta = r[i] * damping;
                v[i] += delta;
                movement = maximum(movement, absolute(delta));
                valid &= absolute(v[i]) <= T(20);
            }
            if (!valid || movement < T(sizeof(T) == sizeof(float) ? 2e-6 : 1e-9)) {
                ++pass;
                break;
            }
#ifdef M62V_REUSE_FACTORS
            reuse = !reuse && movement < T(.015);
#endif
        }
        iterations += pass;
        if (movement > T(.001))
            ++unsettled;
        if (!valid) {
            ++rejected;
            for (unsigned i = 0; i < Nodes; ++i)
                v[i] = previous[i];
        } else {
            updateCaps(source, false);
        }
#ifdef M62V_PREDICT
        for (unsigned i = 0; i < Nodes; ++i)
            velocity[i] = v[i] - previous[i];
#endif
        return {v[MIC], v[AUX], v[CONTROL], v[Q4C], v[Q8C]};
    }
};
