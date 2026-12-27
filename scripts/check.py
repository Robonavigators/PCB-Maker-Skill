#!/usr/bin/env python3
"""Run KiCad ERC and DRC (including connectivity and schematic parity)."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

def run_checks(project,report):
    project=Path(project).resolve()
    if project.suffix not in ('.kicad_sch','.kicad_pcb','.kicad_pro'):
        raise ValueError('Pass a KiCad schematic, PCB or project filename.')
    sch=project.with_suffix('.kicad_sch')
    pcb=project.with_suffix('.kicad_pcb')
    if not sch.is_file() or not pcb.is_file():
        raise ValueError('Matching schematic and PCB are required.')
    report=Path(report).resolve()
    report.mkdir(parents=True,exist_ok=False)
    commands=[
        ('erc',['sch','erc'],sch),
        ('drc',['pcb','drc','--schematic-parity'],pcb)
    ]
    results={}
    for kind,args,src in commands:
        dest=report/f'{kind}.json'
        result=subprocess.run(['kicad-cli',*args,'--severity-all','--exit-code-violations','--format','json','-o',str(dest),str(src)])
        data=json.loads(dest.read_text()) if dest.exists() else None
        if kind=='erc':
            findings=[v for sheet in (data or {}).get('sheets',[]) for v in sheet.get('violations',[])]
            structure_ok=bool(data and 'sheets' in data)
        else:
            keys=('violations','unconnected_items','schematic_parity')
            findings=[v for k in keys for v in (data or {}).get(k,[])]
            structure_ok=bool(data and all(k in data for k in keys))
        results[kind]={'exit_code':result.returncode,'findings':len(findings),'report_valid':structure_ok,
                       'ignored_checks':(data or {}).get('ignored_checks',[])}
    passed=all(v['exit_code']==0 and v['findings']==0 and v['report_valid'] for v in results.values())
    summary={'status':'checks-clean' if passed else 'blocked','checks':results,
             'note':'A clean ERC/DRC is not engineering or manufacturing approval. Review ignored checks, electrical assumptions and actual manufacturer rules.'}
    (report/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    return passed

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('project',type=Path)
    ap.add_argument('report_directory',type=Path)
    a=ap.parse_args()
    sys.exit(0 if run_checks(a.project,a.report_directory) else 1)
if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        sys.exit(f'PCB Maker: {exc}')
