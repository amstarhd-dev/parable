"""Verify and package the reproducible take03 audition excerpts."""
import argparse
import hashlib
from pathlib import Path
import wave
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE=Path(__file__).resolve().parent


def package(audio, source, receipt, target):
    wavs=sorted(audio.glob('*.wav'))
    if len(wavs)!=13:
        raise ValueError('Expected dry plus twelve A/B WAVs')
    files={}
    for path in wavs:
        with wave.open(str(path)) as a:
            if (a.getnchannels(),a.getsampwidth(),a.getframerate(),a.getnframes())!=(1,2,48000,288000):
                raise ValueError('Wrong PCM16 format: '+path.name)
        files[path.name]=path.read_bytes()
    files.update({'README.md':(HERE/'LISTENING.md').read_bytes(),
                  'renders.csv':receipt.read_bytes(),
                  'AUDIO_NOTICE.md':(source/'third_party/klon/AUDIO_NOTICE.md').read_bytes()})
    for name in ('PiRAT-LICENSE.txt','Rodent-LICENSE.txt'):
        files[name]=(source/'third_party/labrat'/name).read_bytes()
    files['SHA256SUMS']=''.join(hashlib.sha256(data).hexdigest()+'  '+name+'\n'
                               for name,data in sorted(files.items())).encode()
    with ZipFile(target,'w') as kit:
        for name,data in sorted(files.items()):
            info=ZipInfo('RAT-take03-AB/'+name,(2026,11,29,0,0,0))
            info.compress_type=ZIP_DEFLATED
            kit.writestr(info,data)
    with ZipFile(target) as kit:
        if kit.testzip() is not None:
            raise ValueError('ZIP CRC error')
    print(hashlib.sha256(target.read_bytes()).hexdigest(),target.name)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('audio','source','receipt','zip'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    package(a.audio,a.source,a.receipt,a.zip)
