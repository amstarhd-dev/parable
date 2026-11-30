"""Audit the exact rounded FIR construction and the local half-band linear delay."""
import csv
import math
import sys
import numpy as np


def taps(factor):
    count=48*factor+1
    weights=[]
    for k in range(count):
        n=k-(count-1)/2
        cutoff=.4/factor
        ideal=2*cutoff if n==0 else math.sin(2*math.pi*cutoff*n)/(math.pi*n)
        angle=2*math.pi*k/(count-1)
        weights.append(np.float32(ideal*(.42-.5*math.cos(angle)+.08*math.cos(2*angle))))
    return (np.asarray(weights,np.float64)/sum(map(float,weights))).astype(np.float32)


def halfband():
    h=np.zeros(17)
    h[8]=1
    for k in range(1,16,2):
        phase=2*math.pi*k/16
        n=k-8
        h[k]=math.sin(.5*math.pi*n)/(math.pi*n)*(.42-.5*math.cos(phase)+.08*math.cos(2*phase))
    h[1::2]/=sum(h[1::2])
    return h


def main():
    h2,h4=taps(2).astype(float),taps(4).astype(float)
    half=halfband()
    expanded=np.zeros(2*h2.size-1)
    expanded[::2]=2*h2
    ordinary=np.convolve(2*h2,h2)[::2]
    frozen=np.convolve(4*h4,h4)[::4]
    local=np.convolve(np.convolve(expanded,half),h4)[::4]
    assert [np.argmax(abs(x)) for x in (ordinary,frozen,local)]==[48,48,50]
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(('hz','ordinary_linear_dB','frozen_linear_dB','local_linear_dB','local_vs_frozen_dB','halfband_dB'))
    for hz in (0,1000,5000,10000,16000,18000,19200,20000,22000,23900,72000,76800):
        def db(h,fs,scale=1):
            return 20*math.log10(max(1e-15,abs(np.sum(h*np.exp(-2j*math.pi*hz*np.arange(h.size)/fs)))/scale))
        base=[]
        if hz<=24000:
            ref=db(frozen,48000)
            base=[db(ordinary,48000),ref,db(local,48000),db(local,48000)-ref]
        else:
            base=["","","",""]
        w.writerow((hz,*base,db(half,192000,2)))


if __name__=='__main__':
    main()
