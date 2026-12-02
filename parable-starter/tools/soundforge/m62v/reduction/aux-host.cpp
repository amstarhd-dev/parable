#include "reduced.h"
#include <cstdio>

int main() {
    m62v_reduced::AuxiliaryStage<192000,false> stage;
    double x;
    while (std::fread(&x,sizeof(x),1,stdin)==1) {
        const auto y=stage.step(float(x));
        const double row[]={y.aux,y.collector};
        if (std::fwrite(row,sizeof(double),2,stdout)!=2) return 1;
    }
    return std::ferror(stdin) ? 1 : 0;
}
