#!/usr/bin/env python3
"""Exercise the supported generation and export paths on a low-voltage sample."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
def run(script,*args,expect=0):
    result=subprocess.run([sys.executable,str(HERE/script),*[str(a) for a in args]])
    if (result.returncode==0)!=(expect==0):
        raise RuntimeError(f'{script}: unexpected status {result.returncode}')
def main():
    plan=json.loads((HERE.parent/'assets/resistor-breakout.json').read_text())
    with tempfile.TemporaryDirectory() as dirname:
        d=Path(dirname)
        run('build.py',HERE.parent/'assets/resistor-breakout.json',d/'project')
        board=d/'project'/f"{plan['name']}.kicad_pcb"
        run('check.py',board,d/'checks')
        assert json.loads((d/'checks/summary.json').read_text())['status']=='checks-clean'
        run('route.py','dsn',board,d/'board.dsn')
        assert (d/'board.dsn').stat().st_size>0
        run('export.py',board,d/'demo-export','--reviewed')
        assert (d/'demo-export/manifest.json').exists()
        assert len(list((d/'demo-export/gerbers').glob('*.drl')))==2
        run('export.py',board,d/'not-approved',expect=1)
        assert not (d/'not-approved').exists()
        nc=json.loads(json.dumps(plan))
        nc['components'][0]['symbol']='Connector_Generic:Conn_01x03'
        nc['components'][0]['footprint']='Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical'
        nc['components'][0]['pins']['3']=None
        nc['components'][0]['description']='Test metadata parity'
        nc['components'][0]['datasheet']='https://example.com/demo-only'
        (d/'nc.json').write_text(json.dumps(nc))
        run('build.py',d/'nc.json',d/'nc-project')
        run('check.py',d/'nc-project'/board.name,d/'nc-check')
        plan['routes']=[]
        (d/'unrouted.json').write_text(json.dumps(plan))
        run('build.py',d/'unrouted.json',d/'unrouted')
        run('check.py',d/'unrouted'/board.name,d/'bad-check',expect=1)
        assert json.loads((d/'bad-check/summary.json').read_text())['status']=='blocked'
        run('export.py',d/'unrouted'/board.name,d/'blocked','--reviewed',expect=1)
        assert not (d/'blocked/gerbers').exists()
        plan['components'][0]['pins']['99']='WRONG'
        (d/'bad-pin.json').write_text(json.dumps(plan))
        run('build.py',d/'bad-pin.json',d/'bad-pins',expect=1)
        assert not (d/'bad-pins').exists()
    print('PASS: project generation, ERC/DRC/parity, DSN, export, approval gate, deliberate NC parity, unrouted and bad-pin rejection')
if __name__=='__main__':
    main()
