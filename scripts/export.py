#!/usr/bin/env python3
"""Run checks, then export fabrication/assembly files for a human-reviewed KiCad design."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
sys.dont_write_bytecode = True
from check import run_checks

def cli(*args):
    subprocess.run(['kicad-cli',*[str(a) for a in args]],check=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('project',type=Path)
    ap.add_argument('output',type=Path,help='New directory')
    ap.add_argument('--reviewed',action='store_true',help='Confirm the human has reviewed this exact revision for export (does not certify board safety).')
    ap.add_argument('--step',action='store_true',help='Optional STEP assembly model; verify model availability.')
    a=ap.parse_args()
    if not a.reviewed:
        ap.error('Obtain human review of the exact design before export; --reviewed is required.')
    pcb=a.project.resolve().with_suffix('.kicad_pcb')
    sch=pcb.with_suffix('.kicad_sch')
    import pcbnew as p
    board=p.LoadBoard(str(pcb))
    count=board.GetCopperLayerCount()
    if count<2 or count%2:
        raise ValueError(f'Unsupported copper-layer count: {count}')
    copper=['F.Cu']+[f'In{i}.Cu' for i in range(1,count-1)]+['B.Cu']
    out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    if not run_checks(pcb,out/'checks'):
        sys.exit('Blocked: see checks/summary.json; no fabrication files exported.')
    gerber=out/'gerbers'
    gerber.mkdir()
    preview=out/'preview'
    preview.mkdir()
    cli('pcb','export','gerbers','--layers',','.join(copper+['F.Mask','B.Mask','F.SilkS','B.SilkS','Edge.Cuts']),'--output',str(gerber)+'/',pcb)
    cli('pcb','export','drill','--format','excellon','--excellon-separate-th','--output',str(gerber)+'/',pcb)
    cli('sch','export','bom','-o',out/'bom.csv',sch)
    cli('pcb','export','pos','--format','csv','--units','mm','--side','both','-o',out/'positions.csv',pcb)
    cli('sch','export','pdf','-o',preview/'schematic.pdf',sch)
    cli('pcb','export','svg','--mode-single','--fit-page-to-board','--layers','F.Cu,B.Cu,F.SilkS,Edge.Cuts','-o',preview/'board.svg',pcb)
    if a.step:
        result=subprocess.run(['kicad-cli','pcb','export','step','-o',str(preview/'assembly.step'),str(pcb)],capture_output=True,text=True)
        log=result.stdout+'\n'+result.stderr
        (preview/'step-export.log').write_text(log)
        print(log)
        result.check_returncode()
        if any(message in log.lower() for message in ('could not add 3d model','file not found','missing 3d model')):
            (preview/'assembly.step').rename(preview/'assembly-partial.step')
            print('WARNING: STEP model is incomplete; inspect step-export.log for missing component models.')
    files=[]
    for file in sorted(out.rglob('*')):
        if file.is_file():
            files.append({'file':file.relative_to(out).as_posix(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
    (out/'manifest.json').write_text(json.dumps({'source':{x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in (pcb,sch)},'files':files,
        'note':'Review Gerbers, drills, BOM, assembly origin/orientation, manufacturer capabilities and stackup before ordering. Paste layers are not exported by default.'},indent=2)+'\n')
    print(f'Exported {out}. These files still require manufacturer-specific review.')
if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,ImportError,subprocess.SubprocessError) as exc:
        sys.exit(f'PCB Maker: {exc}')
