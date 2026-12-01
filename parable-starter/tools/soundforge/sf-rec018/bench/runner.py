"""Guarded Intel Mac Level-Loc bench. Uses the pinned Parable flash transport."""
import csv
import json
from pathlib import Path
import platform
import select
import shutil
import sys
import tempfile
import time

import seed3_runner as shared
from transport import load, flash_once, identify, dfu_path, parse, SERIAL

BLOCKS = 3000
PREFERRED, WET_LIMIT, DEADLINE = 96000, 158400, 480000
CALIBRATION = ('.42 healthy', '1 healthy', '1 leaky')
ENGINE = {1:'Bypass',2:'Healthy',3:'Leaky'}
REGISTERS = ('0', '.42', '1')


def append(directory, name, row):
    path=directory/name
    empty=not path.exists()
    columns={k:v for k,v in row.items() if k!='nonce'}
    with path.open('a',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(columns))
        if empty:
            w.writeheader()
        w.writerow(columns)


def row_ok(row):
    names=('blocks','plain_blocks','peak','mean','deadline','hits','nonfinite','frame_errors',
           'aborted','containment','in_peak_ppm','in_rms_ppm','raw_peak_ppm','raw_rms_ppm')
    v={k:int(row[k]) for k in names}
    shared.require(v['deadline']==DEADLINE and v['blocks']>0 and v['blocks']==v['plain_blocks'] and
                   0<v['mean']<=v['peak']<=DEADLINE and
                   0<=v['raw_rms_ppm']<=v['raw_peak_ppm']<=1000000 and
                   0<=v['in_rms_ppm']<=v['in_peak_ppm'], 'Invalid Level-Loc receipt')
    shared.require(not any(v[k] for k in ('hits','nonfinite','frame_errors','aborted','containment')),
                   'Level-Loc stopped by the callback guard. Partial report saved.')
    return v


def diagnose(port, nonce, log, out):
    print('Running nine muted cases of 3,000 callbacks. About 27 seconds after preparation.')
    port.send('DIAG '+nonce+'\n')
    until=time.monotonic()+60
    rows,maximum=0,0
    while True:
        line=port.line(until)
        log.write(line)
        if not line.startswith(('LOC_ROW ','LOC_END ')):
            continue
        row=parse(line)
        if row['nonce']!=nonce:
            continue
        if line.startswith('LOC_END '):
            shared.require(rows==9 and row['rows']=='9' and row['fatal']=='0' and
                           int(row['preferred'])==int(maximum<=PREFERRED) and
                           int(row['wet'])==int(maximum<=WET_LIMIT),
                           'Incomplete diagnostic or mismatched firmware budget gate')
            return maximum
        if row['mode']!='diag':
            continue
        append(out,'timing.csv',row)
        shared.require(rows<9 and int(row['index'])==rows and int(row['gain_index'])==rows//3 and
                       int(row['engine'])==(3 if rows>=6 else 2),'Unexpected calibration order')
        v=row_ok(row)
        shared.require(v['blocks']==BLOCKS,'Incorrect unprofiled block count')
        rows+=1
        maximum=max(maximum,v['peak'])
        print('Case {}/9, Register {}, peak {} cycles, mean {}, raw peak {:.3f} FS'.format(
              rows,CALIBRATION[(rows-1)//3],v['peak'],v['mean'],v['raw_peak_ppm']/1e6),flush=True)


def budget(peak):
    print('Maximum {} cycles ({:.2f}%).'.format(peak,100*peak/DEADLINE))
    shared.require(0<peak<=WET_LIMIT, '33% ceiling exceeded. Timing is saved and wet audio is held.')
    if peak>PREFERRED:
        print('Preferred 20% target missed. Live audition is isolated.')


def live(port, nonce, log, gain, engine):
    port.send('LIVE {} {} {}\n'.format(gain,engine,nonce))
    expected='LOC_LIVE nonce={} gain_index={} engine={}\n'.format(nonce,gain,engine)
    until=time.monotonic()+5
    while True:
        line=port.line(until)
        log.write(line)
        if line==expected:
            print('{} · Register {}'.format(ENGINE[engine],REGISTERS[gain]),flush=True)
            return


def stop(port, nonce, log):
    port.send('STOP '+nonce+'\n')
    until=time.monotonic()+4
    while True:
        line=port.line(until)
        log.write(line)
        if line=='LOC_STOP nonce={}\n'.format(nonce):
            return


def monitor(port, nonce, log, out):
    gain,engine=1,1
    live(port,nonce,log,gain,engine)
    print('Enter o for healthy, f for leaky, b for bypass, l/m/h for Register, or q/Q to stop.')
    while True:
        if select.select([sys.stdin],[],[],0)[0]:
            key=sys.stdin.readline().strip().lower()
            if key in ('','q'):
                return
            if key in ('b','o','f'):
                engine={'b':1,'o':2,'f':3}[key]
                live(port,nonce,log,gain,engine)
            elif key in ('l','m','h'):
                gain=('l','m','h').index(key)
                live(port,nonce,log,gain,engine)
        line=port.line(time.monotonic()+5)
        log.write(line)
        if line.startswith('LOC_ROW '):
            row=parse(line)
            if row['nonce']==nonce and row['mode']=='live':
                append(out,'live.csv',row)
                v=row_ok(row)
                if int(row['engine'])!=1:
                    shared.require(v['peak']<=WET_LIMIT,'Live exceeded the wet ceiling. Audio is held.')
                print('Live peak {} cycles · input RMS {:.3f} FS · raw output RMS {:.3f} FS'.format(
                      v['peak'],v['in_rms_ppm']/1e6,v['raw_rms_ppm']/1e6),flush=True)


def main():
    shared.require(len(sys.argv)==2 and sys.platform=='darwin' and platform.machine()=='x86_64',
                   'Use RUN_CAPRICORN_REC018.command on Intel macOS')
    manifest,image=load(sys.argv[1])
    out=Path(tempfile.mkdtemp(prefix='Capricorn-Level-Loc-REC018-',dir=str(Path.home()/'Desktop')))
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    try:
        action=input('1 = verify/flash once after the Muff audition, 2 = reconnect to this exact build: ').strip()
        shared.require(action in ('1','2'),'No selection')
        backend=shared.Mac(dfu_path(out),out,SERIAL)
        if action=='1':
            flash_once(backend,manifest,image,out)
        port=backend.open_cdc(45)
        try:
            with (out/'cdc.log').open('w',buffering=1) as log:
                nonce,identity=identify(port,manifest,log)
                (out/'identity.json').write_text(json.dumps(identity,indent=2)+'\n')
                try:
                    shared.require(int(identity['target_samples'])==2304 and identity['target_faults']=='0' and
                                   int(identity['target_peak_ppb'])<=10000 and int(identity['target_ratio_ppm'])<=100,
                                   'Native fixture failed. Audio is held.')
                    budget(diagnose(port,nonce,log,out))
                    monitor(port,nonce,log,out)
                except KeyboardInterrupt:
                    print('Stopping the audition.')
                finally:
                    try:
                        stop(port,nonce,log)
                    except (shared.Stop,OSError):
                        print('Board did not confirm STOP. Use RESET to stop audio.')
        finally:
            port.close()
    finally:
        archive=shutil.make_archive(str(out),'zip',root_dir=str(out))
        print('Saved',out,'and',archive)


if __name__=='__main__':
    try:
        main()
    except (shared.Stop,ValueError,KeyError,OSError) as exc:
        sys.exit('STOP: '+str(exc))
