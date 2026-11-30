    // Q4 steps at the endpoint of this pair. The Q3 predictor sees
    // the prior committed high-rate histories, just as before.
    const float cap=first_.z[0];
    auto q4=input_.open(input,cap);
    const float estimate=input_.loaded(q4,input_.branchCurrent(q4))[2];
    const auto q3=first_.open(estimate,second_.z[0]);
    const float base=q3[0]-first_.terminal[0]*first_.branchCurrent(q3);
    const float residual=base-assumedQ3Base_*(estimate-cap);
    for(unsigned n=0;n<q4.size();++n)q4[n]+=input_.history[n][3]*residual;
    const float current=input_.branchCurrent(q4);
    const float endpoint=input_.commit(input,cap+residual,input_.loaded(q4,current),current);
    const float midpoint=.375f*endpoint+.75f*split_.last-.125f*split_.older;
    split_.older=split_.last;
    split_.last=endpoint;

    // C3 load remains in the high-rate Tone loop. At audio rate the
    // Q1 input conductance is the same fitted linear admittance used
    // for the upstream load. The nonlinear recovery reads the decimated
    // Tone signal and never feeds a delayed state back across the bridge.
    for(float w : {midpoint,endpoint}) {
        const float clipped=first_.advanceSample(w,second_.z[0]);
        const float tone=second_.advanceSample(clipped,split_.c3);
        split_.c3+=split_.advance*(tone-split_.c3);
        split_.tone.push(tone);
    }
    return recovery_.advanceSample(halfDown(split_.tone.read()));
