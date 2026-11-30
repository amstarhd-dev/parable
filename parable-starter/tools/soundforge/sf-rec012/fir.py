"""Report the linear response of the two FIR routes with the circuit bypassed."""
import math
import numpy as np


def taps(count, cutoff):
    i = np.arange(count, dtype=float)
    n = i - count//2
    ideal = 2*cutoff*np.sinc(2*cutoff*n)
    phase = 2*math.pi*i/(count-1)
    w = (ideal*(.42-.5*np.cos(phase)+.08*np.cos(2*phase))).astype(np.float32)
    return (w / np.sum(w,dtype=float)).astype(np.float32).astype(float)


def cascade(outer, inner):
    expanded = np.zeros((len(outer)-1)*5+1)
    expanded[::5]=2*outer
    at_inner = np.convolve(expanded,5*inner)
    at_outer = np.convolve(at_inner,inner)[::5]
    return np.convolve(at_outer,outer)[::2]


def db(h,hz):
    v=np.abs(np.dot(h,np.exp(-2j*math.pi*hz*np.arange(len(h))/48000)))
    return 20*math.log10(max(v,1e-15))


if __name__=='__main__':
    old=taps(769,.4/16)
    frozen=np.convolve(16*old,old)[::16]
    reshaped=cascade(taps(97,.4/2),taps(61,.1))
    assert [np.argmax(abs(x)) for x in (frozen,reshaped)] == [48,54]
    print('hz,SF010_dB,cascade_dB,delta_dB')
    for f in (0,100,1000,5000,10000,16000,18000,19200,20000,22000,23900):
        print(f,db(frozen,f),db(reshaped,f),db(reshaped,f)-db(frozen,f),sep=',')
