#!/usr/bin/env python3
"""Export board to Specctra DSN or import a FreeRouting SES into a new board copy."""
import argparse
from pathlib import Path
import sys

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='action',required=True)
    dsn=sub.add_parser('dsn')
    dsn.add_argument('board',type=Path)
    dsn.add_argument('output',type=Path)
    ses=sub.add_parser('ses')
    ses.add_argument('board',type=Path)
    ses.add_argument('session',type=Path)
    ses.add_argument('output',type=Path)
    a=ap.parse_args()
    if not a.board.is_file() or a.output.exists():
        raise ValueError('Input must exist; output must not already exist.')
    import pcbnew as p
    board=p.LoadBoard(str(a.board.resolve()))
    if a.action=='dsn':
        if a.output.suffix.lower()!='.dsn':
            raise ValueError('Output extension must be .dsn')
        if not p.ExportSpecctraDSN(board,str(a.output.resolve())):
            raise RuntimeError('DSN export failed.')
    else:
        if a.output.suffix.lower()!='.kicad_pcb' or not a.session.is_file():
            raise ValueError('Provide existing SES and new .kicad_pcb output.')
        if not p.ImportSpecctraSES(board,str(a.session.resolve())):
            raise RuntimeError('SES import failed.')
        p.SaveBoard(str(a.output.resolve()),board)
    print(f'Wrote {a.output}. Inspect every route and rerun DRC and schematic parity after import.')
if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,ImportError,RuntimeError) as exc:
        sys.exit(f'PCB Maker: {exc}')
