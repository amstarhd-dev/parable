"""Original synthesized Mars in Capricorn demo phrase."""
import numpy as np


def riff(fs):
    beat = 0.72
    time = np.arange(round((32 * beat + 5) * fs)) / fs
    guitar = np.zeros_like(time)
    rng = np.random.default_rng(51)

    def pick(at, semitone, duration, muted, level):
        t = np.arange(round(duration * fs)) / fs
        fundamental = 73.416 * 2 ** (semitone / 12)
        wave = np.zeros_like(t)
        for h in range(1, 36):
            partial = h * fundamental * np.sqrt(1 + 0.000035 * h*h)
            amp = np.sin(np.pi * 0.16 * h) / h**1.15
            wave += amp * np.sin(2*np.pi*partial*t) * np.exp(-t*(1.1 + h*0.14 + 12*muted))
        wave += 0.10 * rng.standard_normal(len(t)) * np.exp(-t*260)
        envelope = np.minimum(1,t/.002) * np.minimum(1,(duration-t)/.019)
        start = round(at * beat * fs)
        guitar[start:start+len(t)] += level * wave * envelope

    for bar, root in enumerate([0,0,3,0,0,5,1,0]):
        hits = [(0,1.25,False),(2,.13,True),(2.5,.13,True),(3,.13,True),(3.5,.13,True)]
        if bar in [1,4,6]:
            hits = [(0,.15,True),(.75,.14,True),(1.5,.16,True),(2.5,.75,False)]
        if bar == 7:
            hits = [(0,1.9,False)]
        for pos,length,mute in hits:
            pick(bar*4+pos,root,length,mute,1)
            if not mute:
                pick(bar*4+pos+.012,root+7,length,False,.64)
    return guitar[:np.flatnonzero(guitar)[-1]+1]
