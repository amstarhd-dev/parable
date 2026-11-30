#include "port.h"
#include "ts808_device.h"
#include <cmath>

namespace parable::dsp {
namespace {
namespace physical=ts808_detail;
constexpr double pi=3.14159265358979323846;
constexpr unsigned modeCount=5;
constexpr std::array<unsigned,4> sourcePos={Ts808::B1,Ts808::B1,Ts808::B3,Ts808::B3};
constexpr std::array<int,4> sourceNeg={Ts808::E1,-1,Ts808::E3,-1};

template<std::size_t N>
bool invert(std::array<std::array<double,N>,N> a,std::array<std::array<double,N>,N>& b) noexcept {
    for(unsigned k=0;k<N;++k)b[k][k]=1;
    for(unsigned k=0;k<N;++k) {
        unsigned p=k;
        for(unsigned j=k+1;j<N;++j)if(std::abs(a[j][k])>std::abs(a[p][k]))p=j;
        if(std::abs(a[p][k])<1e-24)return false;
        std::swap(a[p],a[k]);std::swap(b[p],b[k]);
        const double d=1/a[k][k];
        for(unsigned j=0;j<N;++j){a[k][j]*=d;b[k][j]*=d;}
        for(unsigned i=0;i<N;++i)if(i!=k) {
            const double scale=a[i][k];
            for(unsigned j=0;j<N;++j){a[i][j]-=scale*a[k][j];b[i][j]-=scale*b[k][j];}
        }
    }
    return true;
}
double diodeCurrent(double v) noexcept {return 2*physical::is*std::sinh(v/physical::nv);}
void add(unsigned& count,unsigned n=1) noexcept {count+=std::min(n,~0u-count);}
}

template<unsigned F>
double TsPort<F>::Row::base(const std::array<double,9>& x) const noexcept {
    double y=bias;
    for(unsigned j=0;j<9;++j)y+=s[j]*x[j];
    return y;
}
template<unsigned F>
double TsPort<F>::Row::evaluate(const std::array<double,9>& x,
                                const std::array<double,2>& u,double current) const noexcept {
    return base(x)+this->u[0]*u[0]+this->u[1]*u[1]-i*current;
}
template<unsigned F>
double TsPort<F>::Map::voltage(double x) const noexcept {
    const double mag=std::min(std::abs(x),Domain);
    const double step=Domain/(Cells*Cells);
    const auto k=std::min(unsigned(std::sqrt(mag/step)),Cells-1);
    const double f=std::clamp((mag-double(k)*k*step)/((2*k+1)*step),0.,1.);
    return std::copysign(v[k]+f*(double(v[k+1])-v[k]),x);
}

template<unsigned F>
#if defined(__arm__)
[[gnu::optimize("Os")]]
#endif
bool TsPort<F>::prepare(float rate,Ts808Controls controls) noexcept {
    if(rate!=48000 || controls.openD2)return false;
    Ts808 original;
    if(!original.prepare(rate,controls))return false;
    clock_=F*rate;
    original.rate_=clock_;
#if defined(TS_PORT_DENSE_REFERENCE)
    if(!original.matrices(false))return false;
#else
    if(!original.matrices(false,&lu_))return false;
#endif
    const auto dc=physical::currents(original.biasUnknowns_,false);
    if(!dc.valid)return false;

    // Let L be the four differential BJT junction rows, G their DC
    // conductances, C their node-current columns. Apply Woodbury via
    // the small stopped solve (I + G L C) dI = G L v_unloaded.
    std::array<std::array<double,4>,4> t{},inv{};
    const auto diff=[&](const auto& m,unsigned row,unsigned col) {
        return m[sourcePos[row]][col]-(sourceNeg[row]<0 ? 0 : m[sourceNeg[row]][col]);
    };
    for(unsigned a=0;a<4;++a)for(unsigned b=0;b<4;++b)t[a][b]=(a==b?1.:0.)+dc.g[a]*diff(original.current_,a,b);
    if(!invert(t,inv))return false;
    const auto loaded=[&](const auto& columns,unsigned row,unsigned j) {
        double c=columns[row][j];
        for(unsigned a=0;a<4;++a)for(unsigned b=0;b<4;++b)
            c-=original.current_[row][a]*inv[a][b]*dc.g[b]*diff(columns,b,j);
        return c;
    };
    for(unsigned r=0;r<Ts808::kNodes;++r) {
        auto& row=nodes_[r];row.bias=original.bias_[r];
        for(unsigned j=0;j<9;++j)row.s[j]=loaded(original.history_,r,j);
        for(unsigned k=0;k<2;++k)row.u[k]=loaded(original.drive_,r,k);
        row.i=loaded(original.current_,r,4);
    }
#if !defined(TS_PORT_DENSE_REFERENCE)
    // Add the same BJT tangents directly to the original tridiagonal stamp.
    // Vbc uses a constant collector, so its derivative is only the base column.
    for(unsigned q=0;q<2;++q) {
        const unsigned b=q ? Ts808::B3 : Ts808::B1;
        const unsigned e=b+1;
        const double forward=dc.g[q*2], reverse=dc.g[q*2+1];
        lu_[b][1]+=forward/physical::bf+reverse/physical::br;
        lu_[b][2]-=forward/physical::bf;
        lu_[e][0]+=-(1+1/physical::bf)*forward+reverse;
        lu_[e][1]+=(1+1/physical::bf)*forward;
    }
    for(unsigned k=0;k<Ts808::kNodes;++k) {
        auto& row=lu_[k];
        const double pivot=row[1]-(k ? row[0]*lu_[k-1][2] : 0);
        if(!std::isfinite(pivot) || std::abs(pivot)<1e-18)return false;
        row[1]=1/pivot;
        row[2]*=row[1];
    }
    for(unsigned k=0;k<9;++k) {
        const auto& branch=original.caps_[k];
        const double rg=branch.series*branch.g;
        conductance_[k]=branch.g;
        scaledVoltage_[k]=2*(1-rg);
        decay_[k]=2*rg-1;
        capBias_[k]=original.capBias_[k];
    }
    tone_=controls.tone;level_=controls.level;
#endif
    const auto subtract=[](Row a,const Row& b) {
        a.bias-=b.bias;a.i-=b.i;
        for(unsigned j=0;j<9;++j)a.s[j]-=b.s[j];
        for(unsigned j=0;j<2;++j)a.u[j]-=b.u[j];
        return a;
    };
    errors_[0]=subtract(nodes_[Ts808::Plus],nodes_[Ts808::Minus]);
    errors_[1]=subtract(nodes_[Ts808::TonePlus],nodes_[Ts808::ToneMinus]);
    junction_=subtract(nodes_[Ts808::Clip],nodes_[Ts808::Minus]);
#if defined(TS_PORT_DENSE_REFERENCE)
    for(unsigned cap=0;cap<9;++cap) {
        const auto& branch=original.caps_[cap];Row row{};
        double rg=branch.series*branch.g, scale=2*(1-rg);
        for(unsigned r=0;r<Ts808::kNodes;++r)if(branch.a[r]!=0) {
            const double a=branch.a[r]*scale;
            row.i+=nodes_[r].i*a;
            for(unsigned k=0;k<2;++k)row.u[k]+=nodes_[r].u[k]*a;
            for(unsigned j=0;j<9;++j)row.s[j]+=nodes_[r].s[j]*a;
        }
        row.s[cap]+=2*rg-1;
        if(cap==0)inputStep_=scale+2*rg-1;
        capacitorStep_[cap]=row;
        capBias_[cap]=original.capBias_[cap];
    }
#endif
    ampBias_={original.biasUnknowns_[5],original.biasUnknowns_[6]};
    diodeBiasCurrent_=diodeCurrent(junction_.bias);
    for(unsigned a=0;a<2;++a)biasDrive_[a]=errors_[a].u[0]*ampBias_[0]+errors_[a].u[1]*ampBias_[1];
    step_=2/(3*clock_);pole_=1+step_*physical::wp;railG_=step_*physical::railG;
    inversePole_={1/pole_,1/(pole_+railG_)};
    gain_={step_*physical::wp*physical::gain/pole_,step_*physical::wp*physical::gain/(pole_+railG_),0};
    for(unsigned a=0;a<3;++a)for(unsigned b=0;b<3;++b) {
        auto& map=maps_[3*a+b];
        const auto h0=gain_[a],h1=gain_[b];
        const double m00=1-h0*errors_[0].u[0],m01=-h0*errors_[0].u[1];
        const double m10=-h1*errors_[1].u[0],m11=1-h1*errors_[1].u[1];
        const double d=m00*m11-m01*m10;
        if(std::abs(d)<1e-18)return false;
        map.inverse={{{m11/d,-m01/d},{-m10/d,m00/d}}};
        for(unsigned k=0;k<2;++k)
            map.port[k]=map.inverse[k][0]*h0*errors_[0].i+map.inverse[k][1]*h1*errors_[1].i;
        map.resistance=junction_.i+junction_.u[0]*map.port[0]+junction_.u[1]*map.port[1];
        if(!(map.resistance>1e-5) || !std::isfinite(map.resistance))return false;
        map.inverseR=1/map.resistance;
        for(unsigned k=0;k<=Cells;++k) {
            const double x=Domain*double(k)*k/(Cells*Cells);
            double lo=0,hi=std::min(x,1.25);
            for(unsigned i=0;i<40;++i) {
                const double v=(lo+hi)*.5;
                if(v+map.resistance*diodeCurrent(v)<x)lo=v;else hi=v;
            }
            map.v[k]=float((lo+hi)*.5);
        }
    }

    const auto windowed=[](auto& fir,double cutoff) {
        const unsigned taps=fir.size();
        double sum=0;
        for(unsigned k=0;k<=taps/2;++k) {
            const double n=double(k)-taps/2u,angle=2*pi*k/(taps-1);
            const auto ideal=n==0 ? 2*cutoff : std::sin(2*pi*cutoff*n)/(pi*n);
            fir[k]=fir[taps-1-k]=float(ideal*(.42-.5*std::cos(angle)+.08*std::cos(2*angle)));
            sum+=fir[k]*(n==0 ? 1 : 2);
        }
        for(auto& v:fir)v=float(v/sum);
    };
    windowed(fir_,.4/(Cascaded ? 2 : F));
    if constexpr(Cascaded)windowed(innerFir_,.1);
    mute_=controls.level==0;prepared_=true;reset();return true;
}

template<unsigned F>
unsigned TsPort<F>::slope(unsigned mode) noexcept {return mode==0 ? 0 : mode<3 ? 1 : 2;}

template<unsigned F>
double TsPort<F>::offset(unsigned mode,double previous) const noexcept {
    if(mode==0)return previous*inversePole_[0];
    if(mode<3) {
        const double rail=mode==1 ? 3 : -3;
        return (previous+rail*railG_)*inversePole_[1];
    }
    const double target=previous+(mode==3 ? 1 : -1)*step_*physical::slew;
    const double rail=std::clamp(target,-3.,3.);
    return rail+(target-rail)/(1+(target==rail ? 0 : railG_));
}
template<unsigned F>
bool TsPort<F>::accepted(unsigned mode,double error,double u) const noexcept {
    // The region solve already enforces the affine state equation. Validate
    // its actual slew-side and rail-side inequalities without solving again.
    if(!std::isfinite(u) || std::abs(u)>3.00101)return false;
    const double raw=physical::wp*(physical::gain*error-u);
    if(mode==3)return raw>=physical::slew;
    if(mode==4)return raw<=-physical::slew;
    if(std::abs(raw)>physical::slew)return false;
    if(mode==1)return u>3;
    if(mode==2)return u<-3;
    return std::abs(u)<=3;
}

#if !defined(TS_PORT_DENSE_REFERENCE)
template<unsigned F>
void TsPort<F>::unloaded(double x) noexcept {
    const double c0=(z_[0]-x)*conductance_[0],c1=z_[1]*conductance_[1],
        c2=z_[2]*conductance_[2],c3=z_[3]*conductance_[3],c4=z_[4]*conductance_[4],
        c5=z_[5]*conductance_[5],c6=z_[6]*conductance_[6],c7=z_[7]*conductance_[7],
        c8=z_[8]*conductance_[8];
    auto& n=delta_;
    n[0]=-c0;n[1]=c1;n[2]=-c1;n[3]=c2+c3;n[4]=-c3;
    n[5]=c4+(1-tone_)*c5;n[6]=tone_*c5;n[7]=c6;n[8]=level_*c7-c6;
    n[9]=-c7;n[10]=c8;n[11]=-c8;
    n[0]*=lu_[0][1];
    for(unsigned k=1;k<Ts808::kNodes;++k)n[k]=(n[k]-lu_[k][0]*n[k-1])*lu_[k][1];
    for(unsigned k=Ts808::kNodes-1;k>0;--k)n[k-1]-=lu_[k-1][2]*n[k];
}

#endif

template<unsigned F>
template<bool Normal>
bool TsPort<F>::region(unsigned a,unsigned b,const Excitation& d) noexcept {
    const unsigned sa=Normal ? 0 : slope(a),sb=Normal ? 0 : slope(b);
    const auto& m=maps_[3*sa+sb];
    const double r0=(Normal ? d.p0*inversePole_[0] : offset(a,d.p0))+gain_[sa]*(d.e0-biasDrive_[0]);
    const double r1=(Normal ? d.p1*inversePole_[0] : offset(b,d.p1))+gain_[sb]*(d.e1-biasDrive_[1]);
    const double u0=m.inverse[0][0]*r0+m.inverse[0][1]*r1;
    const double u1=m.inverse[1][0]*r0+m.inverse[1][1]*r1;
    const double openV=d.open+junction_.u[0]*(u0-ampBias_[0])+junction_.u[1]*(u1-ampBias_[1]);
    const double rhs=openV+m.resistance*diodeBiasCurrent_;
    if(!(std::abs(rhs)<=Domain))return false;
    const double v=m.voltage(rhs),current=(openV-v)*m.inverseR;
    const double a0=u0-m.port[0]*current,a1=u1-m.port[1]*current;
    const double delta0=a0-ampBias_[0],delta1=a1-ampBias_[1];
    const double x0=d.e0+errors_[0].u[0]*delta0+errors_[0].u[1]*delta1-errors_[0].i*current;
    const double x1=d.e1+errors_[1].u[0]*delta0+errors_[1].u[1]*delta1-errors_[1].i*current;
    if(!accepted(a,x0,a0) || !accepted(b,x1,a1))return false;
    oldAmp_[0]=amp_[0];oldAmp_[1]=amp_[1];amp_[0]=a0;amp_[1]=a1;
    ampDelta_[0]=delta0;ampDelta_[1]=delta1;current_=current;diode_=v;
    if constexpr(Normal) {last_[0]=last_[1]=0;}
    else {
        last_[0]=a;last_[1]=b;
        add(rails_,unsigned(std::abs(a0)>3)+unsigned(std::abs(a1)>3));
        add(slews_,unsigned(a>=3)+unsigned(b>=3));
    }
    return true;
}

template<unsigned F>
[[gnu::noinline]] bool TsPort<F>::alternate(const Excitation& d) noexcept {
    unsigned attempts=1;
    bool ok=false;
    for(unsigned a=0;a<modeCount && !ok;++a)
        for(unsigned b=0;b<modeCount && !ok;++b)
            if(a!=last_[0] || b!=last_[1]) {++attempts;ok=region<false>(a,b,d);}
    add(trials_,attempts-1);
    maxTrials_=std::max(maxTrials_,attempts);
    return ok;
}

template<unsigned F>
double TsPort<F>::tick(double x) noexcept {
#if defined(TS_PORT_DENSE_REFERENCE)
    auto s=z_;s[0]-=x;
    const double e0=errors_[0].base(s),e1=errors_[1].base(s);
    const double open=junction_.base(s);
#else
    unloaded(x);
    auto& n=delta_;
    const double e0=errors_[0].bias+(n[Ts808::Plus]-n[Ts808::Minus]);
    const double e1=errors_[1].bias+(n[Ts808::TonePlus]-n[Ts808::ToneMinus]);
    const double open=junction_.bias+(n[Ts808::Clip]-n[Ts808::Minus]);
#endif
    const Excitation d{e0,e1,open,(4*amp_[0]-oldAmp_[0])/3,(4*amp_[1]-oldAmp_[1])/3};
    bool ok=(last_[0] || last_[1]) ? region<false>(last_[0],last_[1],d) : region<true>(0,0,d);
    if(!ok)ok=alternate(d);
#if defined(TS_PORT_DENSE_REFERENCE)
    if(ok)for(unsigned k=0;k<9;++k) {
        const double next=capacitorStep_[k].evaluate(s,ampDelta_,current_)+(k==0 ? inputStep_*x : 0);
        capV_[k]=capBias_[k]+.5*(next+z_[k]);z_[k]=next;
        ok=ok && std::abs(next)<=64 && std::abs(capV_[k])<=32;
    }
    stateAtTick_=s;
#else
    if(ok) {
        for(unsigned k=0;k<Ts808::kNodes;++k) {
            const auto& row=nodes_[k];
            n[k]+=row.u[0]*ampDelta_[0]+row.u[1]*ampDelta_[1]-row.i*current_;
        }
        const std::array<double,9> voltage={x-n[Ts808::B1],n[Ts808::E1]-n[Ts808::Plus],
            n[Ts808::Minus],n[Ts808::Minus]-n[Ts808::Clip],n[Ts808::TonePlus],
            (1-tone_)*n[Ts808::TonePlus]+tone_*n[Ts808::ToneMinus],
            n[Ts808::ToneOut]-n[Ts808::LevelTop],level_*n[Ts808::LevelTop]-n[Ts808::B3],
            n[Ts808::E3]-n[Ts808::Jack]};
        for(unsigned k=0;k<9;++k) {
            const double next=scaledVoltage_[k]*voltage[k]+decay_[k]*z_[k];
            capV_[k]=capBias_[k]+.5*(next+z_[k]);z_[k]=next;
            ok=ok && std::abs(next)<=64 && std::abs(capV_[k])<=32;
        }
    }
#endif
    if(!ok){add(failures_);clearCircuit();return 0;}
    return mute_ ? 0 : node(Ts808::Jack);
}

template<unsigned F>
double TsPort<F>::node(Ts808::Node n) const noexcept {
#if defined(TS_PORT_DENSE_REFERENCE)
    return nodes_[n].evaluate(stateAtTick_,ampDelta_,current_);
#else
    return nodes_[n].bias+delta_[n];
#endif
}
template<unsigned F>
void TsPort<F>::clearCircuit() noexcept {
#if defined(TS_PORT_DENSE_REFERENCE)
    stateAtTick_={};
#else
    delta_={};
#endif
    z_={};amp_=oldAmp_=ampBias_;ampDelta_={};
    current_=0;diode_=junction_.bias;capV_=capBias_;last_={};
}
template<unsigned F>
void TsPort<F>::reset() noexcept {
    clearCircuit();up_.fill(0);down_.fill(0);upIndex_=downIndex_=0;
    innerUp_.fill(0);innerDown_.fill(0);innerUpIndex_=innerDownIndex_=0;
    failures_=outputClamps_=inputClamps_=invalid_=rails_=slews_=trials_=0;maxTrials_=1;
    running_=prepared_;
}
template<unsigned F>
double TsPort<F>::innerRate(float x) noexcept {
    if constexpr(!Cascaded) return tick(x);
    else {
        innerUpIndex_=innerUpIndex_ ? innerUpIndex_-1 : 12;
        innerUp_[innerUpIndex_]=innerUp_[13+innerUpIndex_]=x;
        const auto* values=innerUp_.data()+innerUpIndex_;
        std::array<float,5> up{};
        for(unsigned k=0;k<12;++k)
            for(unsigned p=0;p<5;++p)up[p]+=values[k]*innerFir_[5*k+p];
        up[0]+=values[12]*innerFir_[60];
        double result=0;
        for(unsigned p=0;p<5;++p) {
            innerDownIndex_=innerDownIndex_ ? innerDownIndex_-1 : Inner-1;
            innerDown_[innerDownIndex_]=innerDown_[Inner+innerDownIndex_]=float(tick(5*up[p]));
            if(p==0) {
                const auto* h=innerDown_.data()+innerDownIndex_;
                for(unsigned k=0;k<Inner/2;++k)result+=double(innerFir_[k])*(double(h[k])+h[Inner-1-k]);
                result+=double(innerFir_[Inner/2])*h[Inner/2];
            }
        }
        return result;
    }
}
template<unsigned F>
float TsPort<F>::process(float x) noexcept {
    if(!running_)return 0;
    if(!std::isfinite(x)){add(invalid_);return 0;}
    if(std::abs(x)>2){x=std::clamp(x,-2.f,2.f);add(inputClamps_);}
    upIndex_=upIndex_ ? upIndex_-1 : 48;up_[upIndex_]=up_[49+upIndex_]=x;
    const auto* values=up_.data()+upIndex_;
    add(trials_,F);
    constexpr unsigned phases=Cascaded ? 2 : F;
    std::array<float,phases> up{};
    for(unsigned k=0;k<48;++k)
        for(unsigned p=0;p<phases;++p)up[p]+=values[k]*fir_[phases*k+p];
    up[0]+=values[48]*fir_[48*phases];
    double result=0;
    for(unsigned p=0;p<phases;++p) {
        downIndex_=downIndex_ ? downIndex_-1 : Outer-1;
        down_[downIndex_]=down_[Outer+downIndex_]=float(innerRate(phases*up[p]));
        if(p==0) {
            const auto* h=down_.data()+downIndex_;
            for(unsigned k=0;k<Outer/2;++k)result+=double(fir_[k])*(double(h[k])+h[Outer-1-k]);
            result+=double(fir_[Outer/2])*h[Outer/2];
        }
    }
    result*=.25;
    if(!std::isfinite(result)){add(failures_);clearCircuit();return 0;}
    if(std::abs(result)>1){add(outputClamps_);result=std::clamp(result,-1.,1.);}
    return float(result);
}

template class TsPort<4>;
template class TsPort<8>;
template class TsPort<10>;
template class TsPort<12>;
template class TsPort<16>;

}
