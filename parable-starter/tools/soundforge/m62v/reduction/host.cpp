#include "reduced.h"
#include <cstdio>

int main() {
    m62v_reduced::Model<M62V_FACTOR> model;
    double x;
    while (std::fread(&x,sizeof(x),1,stdin)==1) {
        const auto p=model.step(float(x));
        const double fields[]={p.mic,p.aux,p.control,p.q4,p.q8,p.q3,p.gate,
                               p.distance,p.collector,p.emitter,p.pump};
        if (std::fwrite(fields,sizeof(double),11,stdout)!=11)
            return 1;
    }
    return std::ferror(stdin) ? 1 : 0;
}
