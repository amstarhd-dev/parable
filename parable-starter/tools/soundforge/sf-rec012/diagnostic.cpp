#include "port.h"
#include "ts808_stimulus.h"
#include "lab_wav.h"
#include <algorithm>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <sstream>
#include <string_view>

using namespace parable::dsp;
using lab::require;
constexpr unsigned rate=48000;

struct HardRow {
    unsigned time;
    std::array<double,23> v{};
};

std::vector<HardRow> fixture(const char* path,bool fault) {
    std::ifstream in(path);require(bool(in),"SPICE fixture file");
    std::vector<HardRow> rows;
    std::string text;std::getline(in,text);
    while(std::getline(in,text)) {
        std::istringstream line(text);
        std::string value;
        std::getline(line,value,',');
        if(value!="slew")continue;
        std::getline(line,value,',');
        if(std::stoi(value)!=int(fault))continue;
        for(unsigned k=0;k<5;++k) std::getline(line,value,',');
        HardRow row;
        row.time=unsigned(std::llround(std::stod(value)*8000));
        for(auto& v:row.v){std::getline(line,value,',');v=std::stod(value);}
        rows.push_back(row);
    }
    require(rows.size()>500,"Missing held-out SPICE rows");return rows;
}
struct Measurement {
    double peakNode=0, peakJack=0,peakCap=0,peakAmp=0,sum=0;
    unsigned count=0;
};
template<class Nodes,class Caps,class Amps>
void observe(Measurement& m,const HardRow& r,Nodes node,Caps cap,Amps amp) {
    for(unsigned p=0;p<12;++p) {
        const auto e=std::abs(node(p)-r.v[p]);
        m.peakNode=std::max(m.peakNode,e);
        if(p==Ts808::Jack)m.peakJack=std::max(m.peakJack,e);
        m.sum+=e*e;++m.count;
    }
    for(unsigned a=0;a<2;++a) m.peakAmp=std::max(m.peakAmp,std::abs(amp(a)-r.v[12+a]));
    for(unsigned c=0;c<9;++c) m.peakCap=std::max(m.peakCap,std::abs(cap(c)-r.v[14+c]));
}
float hardInput(unsigned n,unsigned fs) {return ts808lab::periodic(double(n)/fs,.8,10000,false);}
void spiceLine(const char* variant,unsigned fs,const Measurement& m,unsigned fails,unsigned rails,unsigned slews) {
    const double peak=std::max(m.peakNode,m.peakAmp);
    std::cout<<variant<<','<<fs<<','<<peak<<','<<m.peakNode<<','<<m.peakAmp<<','<<m.peakJack<<','
             <<m.peakCap<<','<<std::sqrt(m.sum/m.count)<<','<<fails<<','
             <<1e6*rails/fs<<','<<1e6*slews/fs<<','<<(peak<=.1 && m.peakJack<=.001 && !fails)<<'\n';
}
void fullSpice(const std::vector<HardRow>& rows,unsigned factor,bool fault,bool dense=false) {
    Ts808 circuit;
    const auto fs=rate*factor;
    require(circuit.prepare(fs,{1,.5f,.5f,fault},Ts808Rate::Reference1x),"Full SPICE prepare");
    Measurement m;unsigned n=0;
    for(auto& row:rows) {
        for(;n<=row.time*(dense ? 1 : fs/8000);++n)circuit.process(hardInput(n,fs));
        observe(m,row,[&](unsigned p){return circuit.nodes()[p];},[&](unsigned c){return circuit.capacitorVolts(c);},
                  [&](unsigned a){return circuit.internalVolts(a);});
    }
    spiceLine(fault?"original_open_D2":"full",fs,m,circuit.failures(),circuit.railSamples(),circuit.slewSamples());
}
template<unsigned Factor>
void portSpice(const std::vector<HardRow>& rows,bool dense=false) {
    TsPort<Factor> circuit;
    require(circuit.prepare(rate,{1,.5f,.5f,false}),"Port SPICE prepare");
    const unsigned fs=Factor*rate;Measurement m;unsigned n=0;
    for(auto& row:rows) {
        for(;n<=row.time*(dense ? 1 : fs/8000);++n)circuit.inspectTick(hardInput(n,fs));
        observe(m,row,[&](unsigned p){return circuit.node(Ts808::Node(p));},[&](unsigned c){return circuit.capacitor(c);},
                  [&](unsigned a){return circuit.amp(a);});
    }
    spiceLine("port",fs,m,circuit.failures(),circuit.railSamples(),circuit.slewSamples());
}

std::vector<HardRow> denseRows(const char* path,unsigned rate) {
    std::ifstream in(path);require(bool(in),"Dense SPICE fixture file");
    std::vector<HardRow> rows;
    std::string text;std::getline(in,text);
    while(std::getline(in,text)) {
        std::istringstream line(text);
        std::string value;
        std::getline(line,value,',');
        if(std::stoul(value)!=rate)continue;
        std::getline(line,value,',');
        HardRow row;row.time=unsigned(std::stoul(value));
        for(auto& v:row.v){std::getline(line,value,',');v=std::stod(value);}
        rows.push_back(row);
    }
    require(rows.size()>=2300,"Incomplete dense SPICE comparison");
    return rows;
}

template<unsigned Factor>
void guards() {
    TsPort<Factor> m,b;
    for(float drive:{0.f,.5f,1.f}) for(float tone:{0.f,.5f,1.f}) for(float level:{0.f,.5f,1.f}) {
        const Ts808Controls controls{drive,tone,level,false};
        require(m.prepare(rate,controls) && b.prepare(rate,controls),"Port control preparation");
        require(!m.prepare(rate,{drive,tone,level,true}),"Healthy-only port accepted open D2");
        for(unsigned n=0;n<1500;++n) {
            const auto x=n<1000 ? float(.8*std::sin(2*ts808lab::pi*10000*n/rate)) : 0.f;
            const float y=m.process(x);require(std::isfinite(y)&&std::abs(y)<=1 && (!level ? y==0 : true),"Bounded port");
            require(y==b.process(x),"Determinism");
        }
        require(m.process(NAN)==0 && m.process(INFINITY)==0 && m.invalidInputs()==2,"Nonfinite input handling");
        for(unsigned i=0;i<256;++i) require(std::isfinite(m.process(i%2 ? 21.f : -21.f)),"Out-of-range input");
        require(m.inputClamps()==256,"Overrange counter");
        std::cout<<Factor<<','<<drive<<','<<tone<<','<<level<<','<<m.failures()<<','<<m.outputClamps()<<','
                 <<m.railSamples()<<','<<m.slewSamples()<<','<<m.regionTrials()<<','<<m.maximumTrials()<<'\n';
        m.stop();require(m.process(.1f)==0,"Stopped output");
        m.reset();
        for(unsigned i=0;i<512;++i) require(std::abs(m.process(0))<1e-8,"Reset silence");
    }
}

void overload() {
    std::cout<<"path,volts,reference_rails,reference_slews,reference_faults,port_rails,port_slews,port_faults,max_trials\n";
    for(bool direct:{false,true}) for(float volts:{.2f,.4f,.8f,1.f,1.25f,1.6f,1.9f,2.f}) {
        Ts808 full;
        TsPort<10> compact;
        const Ts808Controls fixed{1,.5f,.5f,false};
        const unsigned fullRate=direct ? 768000 : 48000;
        const unsigned portRate=direct ? 480000 : 48000;
        require(full.prepare(fullRate,fixed,direct ? Ts808Rate::Reference1x : Ts808Rate::Oversampled16x),
                "Overload reference preparation");
        require(compact.prepare(48000,fixed),"Overload port preparation");
        for(unsigned i=0;i<fullRate/5;++i) {
            const auto x=i<fullRate/10 ? volts : -volts;
            require(std::isfinite(full.process(x)),"Nonfinite reference overload output");
        }
        for(unsigned i=0;i<portRate/5;++i) {
            const auto x=i<portRate/10 ? volts : -volts;
            require(std::isfinite(direct ? compact.inspectTick(x) : compact.process(x)),
                    "Nonfinite compact overload output");
        }
        std::cout<<(direct?"unfiltered_inner":"complete")<<','<<volts<<','<<full.railSamples()<<','
                 <<full.slewSamples()<<','<<full.failures()<<','<<compact.railSamples()<<','
                 <<compact.slewSamples()<<','<<compact.failures()<<','<<compact.maximumTrials()<<'\n';
    }
}
template<unsigned F>
void costs(const lab::Wave& take) {
    using Clock=std::chrono::steady_clock;
    const auto time=[&](auto& circuit,float gain,double* seconds) {
        circuit.reset();volatile float sink=0;
        const auto a=Clock::now();
        for(unsigned n=0;n<48000;++n)sink=circuit.process(take.samples[n]*gain);
        const auto b=Clock::now();(void)sink;*seconds=std::chrono::duration<double,std::nano>(b-a).count()/48000;
    };
    float m=0;for(float x:take.samples)m=std::max(m,std::abs(x));const float gain=.2f/m;
    for(float drive:{0.f,.5f,1.f}) {
        TsPort<F> compact; Ts808 original;
        require(original.prepare(rate,{drive,.5f,.5f,false}),"Original timing prepare");
        require(compact.prepare(rate,{drive,.5f,.5f,false}),"Port timing prepare");
        std::array<double,3> ref{},newPath{};
        for(unsigned k=0;k<3;++k) {
            if(k%2) {time(compact,gain,&newPath[k]);time(original,gain,&ref[k]);}
            else {time(original,gain,&ref[k]);time(compact,gain,&newPath[k]);}
        }
        std::sort(ref.begin(),ref.end());std::sort(newPath.begin(),newPath.end());
        std::cout<<F<<','<<drive<<','<<ref[1]<<','<<newPath[1]<<','<<ref[1]/newPath[1]<<','<<sizeof(compact)<<','
                 <<compact.regionTrials()<<','<<compact.maximumTrials()<<'\n';
    }
}
int main(int argc,char** argv) {
    require(argc==3,"diagnostic spice|dense|guards|overload|timing ARG");
    std::cout<<std::setprecision(10);
    const std::string_view mode=argv[1];
    if(mode=="spice" || mode=="dense") {
        std::cout<<"variant,inner_hz,all_node_or_amp_peak_V,node_peak_V,amp_peak_V,jack_peak_V,cap_peak_V,node_rms_V,faults,rail_us,slew_us,pass\n";
        if(mode=="dense") {
            for(unsigned f:{4,8,10,12,16,32})fullSpice(denseRows(argv[2],f*rate),f,false,true);
            portSpice<4>(denseRows(argv[2],4*rate),true);
            portSpice<8>(denseRows(argv[2],8*rate),true);
            portSpice<10>(denseRows(argv[2],10*rate),true);
            portSpice<12>(denseRows(argv[2],12*rate),true);
            portSpice<16>(denseRows(argv[2],16*rate),true);
            return 0;
        }
        const auto rows=fixture(argv[2],false);
        for(unsigned factor:{2,4,8,10,12,14,16,32})fullSpice(rows,factor,false);
        portSpice<4>(rows);portSpice<8>(rows);portSpice<10>(rows);portSpice<12>(rows);portSpice<16>(rows);
        fullSpice(fixture(argv[2],true),16,true);
    } else if(mode=="guards") {
        std::cout<<"factor,drive,tone,level,faults,clamps,rail_ticks,slew_ticks,region_trials,max_region_trials\n";
        guards<4>();guards<8>();guards<10>();guards<12>();guards<16>();
    } else if(mode=="overload") overload();
    else if (mode=="timing") {
        std::cout<<"factor,drive,reference_ns,port_ns,ratio,port_bytes,region_trials,max_region_trials\n";
        const auto take=lab::read(argv[2]);costs<10>(take);costs<12>(take);costs<16>(take);
    } else require(false,"Unknown diagnostic mode");
}
