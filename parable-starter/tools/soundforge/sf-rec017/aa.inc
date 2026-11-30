        float voltage=std::copysign(lookup(table,index),demand);
        if constexpr(RateMode==2) {
            // Integrate the exact piecewise-linear positive map. Its odd
            // extension has an even primitive. Outside the table use the
            // same clamped endpoint as the ordinary lookup.
            const float position=index>=0 ? std::min(index,float(mapSize-1)) : 0;
            const auto i=std::min(unsigned(position),mapSize-2);
            const float left=i<256 ? i/256.f : 1+(i-256)/8.f;
            const float integral=amplitude>33.f ? aa.area.back()+(amplitude-33.f)*table.back()
                : aa.area[i]+(amplitude-left)*.5f*(table[i]+std::abs(voltage));
            const float dx=demand-aa.previous;
            float difference=0;
            if(std::abs(dx)>1e-4f*(1+amplitude))
                difference=(integral-aa.integral)/dx-.5f*(voltage+aa.value);
            if(commit) {
                aa.previous=demand;aa.integral=integral;aa.value=voltage;
            }
            voltage+=difference;
        }
        return capPortConductance*(demand-voltage);
