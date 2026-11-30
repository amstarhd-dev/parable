"""Check the FIR pair's base-rate impulse peak and physical transfer independently."""

import csv
import sys
import numpy as np


def pair(factor, skip_zeros=False):
    midpoint=24*factor
    offset=np.arange(-midpoint,midpoint+1,dtype=float)
    cutoff=.4/factor
    h=2*cutoff*np.sinc(2*cutoff*offset)*np.blackman(len(offset))
    h=(h.astype(np.float32)/sum(h)).astype(np.float32).astype(float)
    down=h.copy()
    if skip_zeros:down[(offset!=0)&(offset%5==0)]=0
    response=(factor*np.convolve(h,down))[::factor]
    if np.argmax(abs(response))!=48 or not np.allclose(response,response[::-1],atol=1e-15):
        raise ValueError('Wrong known transport')
    return response


def main():
    writer=csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow(('model','frequency_hz','magnitude_dB','impulse_peak_frames'))
    for model,rate,skip in (('original',4,False),('a',2,False),('b',4,True)):
        impulse=pair(rate,skip)
        for f in (0,1000,8500,16000,18000,19200,20000,23033):
            h=impulse@np.exp(-2j*np.pi*f*np.arange(len(impulse))/48000)
            writer.writerow((model,f,format(20*np.log10(abs(h)),'.10g'),48))


if __name__=='__main__':
    main()
