// Linear-phase 96↔192 kHz halfband. Keep every nonlinear cell at 192 kHz.
// Halfband equiripple coefficients from fit_transport.py. Even offsets
// (except the center) are exactly zero.
constexpr float halfband[]{-0.0030000848f,0.0185848809f,-0.0698482073f,0.3042164736f};

template<class T>
float halfUpOdd(const T* s) noexcept {
    return 2*((s[0]+s[7])*halfband[0]+(s[1]+s[6])*halfband[1]
             +(s[2]+s[5])*halfband[2]+(s[3]+s[4])*halfband[3]);
}

template<class T>
float halfDown(const T* s) noexcept {
    return .5f*s[8]+((s[1]+s[15])*halfband[0]+(s[3]+s[13])*halfband[1])
                   +((s[5]+s[11])*halfband[2]+(s[7]+s[9])*halfband[3]);
}
