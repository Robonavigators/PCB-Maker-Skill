#!/usr/bin/env python3
"""Generate single-sheet, single-unit KiCad schematic and PCB from a reviewed JSON plan."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET

TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+')
def q(value):
    return json.dumps(str(value), ensure_ascii=False)
def raw(value):
    return json.loads(value) if value.startswith('"') else value
def parse(text):
    root = []
    stack = [root]
    for t in TOKEN.findall(text):
        if t == '(':
            child = []
            stack[-1].append(child)
            stack.append(child)
        elif t == ')':
            if len(stack) == 1:
                raise ValueError("Unexpected closing parenthesis")
            stack.pop()
        else:
            stack[-1].append(t)
    if len(stack) != 1 or len(root) != 1:
        raise ValueError("Malformed S-expression")
    return root[0]
def sexp(node):
    return '(' + ' '.join(sexp(x) if isinstance(x,list) else x for x in node) + ')'
def children(node, key):
    return [v for v in node if isinstance(v,list) and v and v[0] == key]
def one(node, key):
    return next(iter(children(node,key)), None)
def uid():
    return str(uuid.uuid4())
def n(x):
    return f"{x:.6f}".rstrip('0').rstrip('.') or "0"
def xy(p):
    return ' '.join(n(v) for v in p)
def point(p):
    if not isinstance(p,list) or len(p)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in p):
        raise ValueError(f"Expected two finite millimetre coordinates, got {p!r}")
    return p
def require(condition,message):
    if not condition:
        raise ValueError(message)
def call(args):
    subprocess.run([str(x) for x in args],check=True)
def libname(value):
    require(isinstance(value,str) and re.fullmatch(r'[A-Za-z0-9_.+\-]+:[A-Za-z0-9_.+\-]+',value),f"Invalid library ID: {value}")
    return value.split(':',1)
def symbol_data(symbol_root,lib_id):
    library, name = libname(lib_id)
    data = parse((symbol_root/f"{library}.kicad_sym").read_text(encoding="utf-8"))
    sym = next((s for s in children(data,'symbol') if raw(s[1])==name),None)
    require(sym is not None,f"Symbol not found: {lib_id}")
    require(not one(sym,'extends'),f"{lib_id} is a derived symbol; resolve it in KiCad or use a standalone symbol.")
    sym[1]=q(lib_id)
    pins={}
    for unit in children(sym,'symbol'):
        suffix=raw(unit[1]).rsplit('_',2)[-2:]
        require(suffix[0] in ('0','1'),f"{lib_id} is multi-unit; use the native KiCad workflow.")
        if suffix[1] not in ('0','1'):
            continue
        for pin in children(unit,'pin'):
            num=raw(one(pin,'number')[1])
            a=one(pin,'at')
            require(num not in pins,f"Repeated pin {num} in {lib_id}; use the native KiCad workflow.")
            pins[num]=(float(a[1]),float(a[2]),int(float(a[3]))%360)
    require(pins,f"No supported pins in {lib_id}")
    props={raw(p[1]):p for p in children(sym,'property')}
    return sym,pins,props

def make_schematic(plan,name,path,symbol_root):
    rootid=uid()
    cache={}
    objects=[]
    nets_expected={}
    references=set()
    ids={}
    for c in plan['components']:
        ref=c['ref']
        require(re.fullmatch(r'[A-Za-z]+[0-9]+',ref) and ref not in references,f"Invalid or repeated reference {ref}")
        references.add(ref)
        libname(c['footprint'])
        li=c['symbol']
        if li not in cache:
            cache[li]=symbol_data(symbol_root,li)
        sym,pins,props=cache[li]
        px,py=point(c['schematic'])
        require(all(abs(v/1.27-round(v/1.27))<1e-6 for v in (px,py)),f"{ref}: align schematic origin to 1.27 mm grid")
        require(set(c['pins'])==set(pins),f"{ref}: assign every symbol pin explicitly; expected {sorted(pins)}, got {sorted(c['pins'])}")
        syid=uid()
        ids[ref]=syid
        placement=[f'(symbol (lib_id {q(li)}) (at {xy([px,py])} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {q(syid)})']
        for key,val in [('Reference',ref),('Value',c['value']),('Footprint',c['footprint']),('Datasheet',c.get('datasheet','~')),('Description',c.get('description',''))]:
            prop=props.get(key)
            relative=one(prop,'at') if prop else None
            if relative:
                x,y,angle=float(relative[1]),float(relative[2]),float(relative[3])
            else:
                x,y,angle=0,0,0
            justify=''
            # Library defaults may rely on KiCad's graphical auto-placement.
            # Provide legible horizontal fields for common vertical resistors.
            if li in ('Device:R','Device:R_US') and key in ('Reference','Value'):
                x,y,angle=3.81,(1.27 if key=='Reference' else -1.27),0
                justify=' (justify left)'
            override=c.get('schematic_fields',{}).get(key)
            if override is not None:
                require(isinstance(override,list) and len(override)==3,f"{ref}: field override needs [dx,dy,angle]")
                dx,dy=point(override[:2])
                angle=override[2]
                require(angle in (0,90),f"{ref}: field angle must be 0 or 90")
                x,y=dx,-dy
                justify=''
            hidden=' (hide yes)' if key not in ('Reference','Value') else ''
            placement.append(f'(property {q(key)} {q(val)} (at {xy([px+x,py-y])} {n(angle)}) (effects (font (size 1.27 1.27)){justify}{hidden}))')
        for pin,(x,y,a) in pins.items():
            placement.append(f'(pin {q(pin)} (uuid {q(uid())}))')
            start=[px+x,py-y]
            net=c['pins'][pin]
            if net is None:
                objects.append(f'(no_connect (at {xy(start)}) (uuid {q(uid())}))')
                continue
            require(isinstance(net,str) and re.fullmatch(r'[A-Za-z0-9_+.\-]+',net),f"{ref}.{pin}: invalid net label {net!r}")
            nets_expected.setdefault(net,set()).add((ref,pin))
            # Stub points out from the symbol; labels attach to its outer endpoint.
            dx,dy={0:(-1,0),90:(0,1),180:(1,0),270:(0,-1)}[a]
            end=[start[0]+dx*5.08,start[1]+dy*5.08]
            angle=0 if dx else 90
            objects.append(f'(wire (pts (xy {xy(start)}) (xy {xy(end)})) (stroke (width 0) (type default)) (uuid {q(uid())}))')
            objects.append(f'(label {q(net)} (at {xy(end)} {angle}) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid {q(uid())}))')
        placement.append(f'(instances (project {q(name)} (path {q("/"+rootid)} (reference {q(ref)}) (unit 1)))))')
        objects.append(' '.join(placement))
    for net,nodes in nets_expected.items():
        require(len(nodes)>=2,f"Net {net} has only one connection; check plan or mark deliberate NC null.")
    lib_symbols=' '.join(sexp(item[0]) for item in cache.values())
    path.write_text(f'(kicad_sch (version 20250114) (generator "pcb-maker") (uuid {q(rootid)}) (paper "A4")\n(lib_symbols {lib_symbols})\n'+'\n'.join(objects)+f'\n(sheet_instances (path "/" (page "1"))))\n',encoding='utf-8')
    return rootid,ids,nets_expected

def read_nets(netlist,expected,expected_nc):
    data=ET.parse(netlist)
    found={}
    assignments={}
    nc_found=set()
    for net in data.findall('./nets/net'):
        name=net.attrib['name']
        nodes={(v.attrib['ref'],v.attrib['pin']) for v in net.findall('node')}
        short=name.lstrip('/')
        if short.startswith('unconnected-('):
            require(len(nodes)==1 and nodes.issubset(expected_nc),f"Unexpected unconnected pin(s) in schematic: {nodes}")
            nc_found.update(nodes)
            for node in nodes:
                assignments[node]=name
            continue
        require(short in expected,f"Unexpected electrical net from KiCad: {name}")
        require(nodes==expected[short],f"Schematic connectivity mismatch {name}: {nodes} != {expected[short]}")
        found[short]=name
        for node in nodes:
            assignments[node]=name
    require(set(found)==set(expected),f"Missing schematic nets: {set(expected)-set(found)}")
    require(nc_found==expected_nc,f"Missing intentional NC annotations: {expected_nc-nc_found}")
    return found,assignments

def make_board(plan,path,fp_root,rootid,ids,found,assignments):
    import pcbnew as p
    board=p.BOARD()
    board.SetCopperLayerCount(2)
    vec=lambda x,y:p.VECTOR2I(p.FromMM(x),p.FromMM(y))
    bx,by=point(plan['board']['origin'])
    w,h=point(plan['board']['size'])
    require(w>0 and h>0,"Board dimensions must be positive")
    corners=[(bx,by),(bx+w,by),(bx+w,by+h),(bx,by+h)]
    for start,end in zip(corners,corners[1:]+corners[:1]):
        edge=p.PCB_SHAPE()
        edge.SetShape(p.SHAPE_T_SEGMENT)
        edge.SetStart(vec(*start))
        edge.SetEnd(vec(*end))
        edge.SetLayer(p.Edge_Cuts)
        edge.SetWidth(p.FromMM(0.05))
        board.Add(edge)
    nets={}
    for full in sorted(set(assignments.values())):
        net=p.NETINFO_ITEM(board,full)
        board.Add(net)
        nets[full]=net
    pads={}
    for c in plan['components']:
        library,footprint=libname(c['footprint'])
        fp=p.FootprintLoad(str(fp_root/f"{library}.pretty"),footprint)
        require(fp is not None,f"Footprint not found: {c['footprint']}")
        fp.SetFPIDAsString(c['footprint'])
        fp.SetReference(c['ref'])
        fp.SetValue(str(c['value']))
        fp.GetField(p.FIELD_T_DATASHEET).SetText('' if c.get('datasheet','~')=='~' else c['datasheet'])
        fp.GetField(p.FIELD_T_DESCRIPTION).SetText(c.get('description',''))
        fp.SetPosition(vec(*point(c['position'])))
        angle=c.get('rotation',0)
        require(type(angle) in (int,float) and math.isfinite(angle),f"Invalid rotation on {c['ref']}")
        fp.SetOrientationDegrees(angle)
        fp_path=p.KIID_PATH()
        fp_path.append(p.KIID(rootid))
        fp_path.append(p.KIID(ids[c['ref']]))
        fp.SetPath(fp_path)
        board.Add(fp)
        seen=set()
        for pad in fp.Pads():
            pin=pad.GetNumber()
            if not pin: # mechanical/nonplated hole
                continue
            require(pin in c['pins'],f"{c['ref']}: footprint pad {pin} has no schematic pin")
            seen.add(pin)
            net=assignments.get((c['ref'],pin))
            if net:
                pad.SetNet(nets[net])
            pads.setdefault(f"{c['ref']}.{pin}",[]).append(pad)
        require(seen==set(c['pins']),f"{c['ref']}: footprint pads {seen} do not match symbol pins {set(c['pins'])}")
    for route in plan.get('routes',[]):
        net=found[route['net']]
        layer={'F.Cu':p.F_Cu,'B.Cu':p.B_Cu}[route.get('layer','F.Cu')]
        width=route['width']
        require(type(width) in (int,float) and width>0 and math.isfinite(width),"Track width must be positive")
        points=[]
        for v in route['points']:
            if isinstance(v,str):
                pad_list=pads.get(v,[])
                require(len(pad_list)==1,f"Route endpoint {v} must identify one pad")
                pad=pad_list[0]
                require(pad.GetNetname()==net and pad.IsOnLayer(layer),f"{v} is not on net/layer {net}/{route.get('layer','F.Cu')}")
                points.append(pad.GetPosition())
            else:
                points.append(vec(*point(v)))
        require(len(points)>=2,"A route needs at least two points")
        for a,b in zip(points,points[1:]):
            require(a!=b,"Zero-length track")
            track=p.PCB_TRACK(board)
            track.SetStart(a)
            track.SetEnd(b)
            track.SetWidth(p.FromMM(width))
            track.SetLayer(layer)
            track.SetNet(nets[net])
            board.Add(track)
    for v in plan.get('vias',[]):
        net=found[v['net']]
        diameter,drill=v['diameter'],v['drill']
        require(type(diameter) in (int,float) and type(drill) in (int,float) and math.isfinite(diameter) and math.isfinite(drill) and diameter>drill>0,"Via diameter must exceed drill > 0")
        via=p.PCB_VIA(board)
        via.SetPosition(vec(*point(v['position'])))
        via.SetWidth(p.FromMM(diameter))
        via.SetDrill(p.FromMM(drill))
        via.SetViaType(p.VIATYPE_THROUGH)
        via.SetLayerPair(p.F_Cu,p.B_Cu)
        via.SetNet(nets[net])
        board.Add(via)
    p.SaveBoard(str(path),board)

def write_library_tables(plan,folder,symbol_root,footprint_root):
    for key,root,suffix,table,env in [
        ('symbol',symbol_root,'.kicad_sym','sym','SYMBOL'),
        ('footprint',footprint_root,'.pretty','fp','FOOTPRINT')
    ]:
        names=sorted({libname(c[key])[0] for c in plan['components']})
        entries=[]
        for name in names:
            # Reference installed libraries, not copied/relicensed third-party assets.
            uri=(root/f"{name}{suffix}").resolve().as_posix()
            if root.resolve()==Path(f"/usr/share/kicad/{'symbols' if key=='symbol' else 'footprints'}"):
                major=subprocess.check_output(['kicad-cli','version'],text=True).strip().split('.')[0]
                uri=f"${{KICAD{major}_{env}_DIR}}/{name}{suffix}"
            entries.append(f'(lib (name {q(name)}) (type "KiCad") (uri {q(uri)}) (options "") (descr ""))')
        (folder/f"{table}-lib-table").write_text(f'({table}_lib_table (version 7)\n'+'\n'.join(entries)+')\n',encoding='utf-8')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('plan',type=Path)
    ap.add_argument('output',type=Path,help='New output directory; never overwrites')
    ap.add_argument('--symbols',type=Path,default=Path(os.getenv('KICAD_SYMBOL_DIR','/usr/share/kicad/symbols')))
    ap.add_argument('--footprints',type=Path,default=Path(os.getenv('KICAD_FOOTPRINT_DIR','/usr/share/kicad/footprints')))
    args=ap.parse_args()
    plan=json.loads(args.plan.read_text())
    name=plan['name']
    require(re.fullmatch(r'[A-Za-z0-9_-]+',name),"Project name must be a simple filename")
    require(plan['components'],"At least one component required")
    require(not args.output.exists(),f"Output already exists: {args.output}")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as stage:
        temp=Path(stage)/name
        temp.mkdir()
        write_library_tables(plan,temp,args.symbols,args.footprints)
        (temp/f"{name}.kicad_pro").write_text(json.dumps({"meta":{"filename":f"{name}.kicad_pro","version":1}},indent=2)+'\n')
        sch=temp/f"{name}.kicad_sch"
        net=temp/f"{name}.xml"
        rootid,ids,expected=make_schematic(plan,name,sch,args.symbols)
        call(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',net,sch])
        expected_nc={(c["ref"],pin) for c in plan["components"] for pin,value in c["pins"].items() if value is None}
        found,assignments=read_nets(net,expected,expected_nc)
        make_board(plan,temp/f"{name}.kicad_pcb",args.footprints,rootid,ids,found,assignments)
        (temp/'circuit-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        temp.rename(args.output)
    print(f"Generated {args.output}. Run checks before any manufacturing export.")
if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,IndexError,ImportError,ET.ParseError,subprocess.CalledProcessError) as e:
        sys.exit(f"PCB Maker: {e}")
