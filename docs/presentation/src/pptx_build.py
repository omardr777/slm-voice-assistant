"""pptx.json -> ../Presentation.pptx: editable text and shapes, click animations, script in the speaker notes."""
import copy,json,re,runpy
from pptx.oxml import parse_xml
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR,MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR,PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu,Pt
H=Path(__file__).parent; U=6350  # EMU per deck pixel: 1920 px = 13.33 in
notes={}
for name,part,when,dur,_,_,slides,_ in runpy.run_path(str(H/'script.py'))['P']:
    for i,t in slides: notes[i]=f'{name}\n\n'+re.sub(r'\s*\[click\]\s*','\n\n[click] ',t)
E=lambda v:Emu(int(v*U)); P=Presentation(); P.slide_width,P.slide_height=E(1920),E(1080)
rgb=lambda c:RGBColor(*map(int,c[:3]))
def cell_lines(z):
    pr=z._tc.get_or_add_tcPr()
    for n,(tag,on) in enumerate((('lnL',0),('lnR',0),('lnT',0),('lnB',1))):
        fill='<a:solidFill><a:srgbClr val="2B3A5C"/></a:solidFill>' if on else '<a:noFill/>'
        pr.insert(n,parse_xml(f'<a:{tag} xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" w="12700">{fill}</a:{tag}>'))
def alpha(fill,a):
    if a<1: etree.SubElement(fill._xPr.find(qn('a:solidFill'))[0],qn('a:alpha')).set('val',str(int(a*100000)))
def put(tf,runs,lh=None,al=None):
    p=tf.paragraphs[0]
    if al=='center': p.alignment=PP_ALIGN.CENTER
    if lh: p.line_spacing=Pt(lh/2)
    for i,r in enumerate(runs):
        if r.get('br'): p.add_line_break(); continue
        x=p.add_run(); prev=i==0 or runs[i-1].get('br'); x.text=r['x'].lstrip() if prev else r['x']; f=x.font; f.name,f.size,f.bold=r['f'],Pt(r['size']/2),r['bold']; f.color.rgb=rgb(r['col'])
        if r.get('strike'): x._r.get_or_add_rPr().set('strike','sngStrike')
def film(slide,path,poster):
    """Full-screen film that starts on the first click."""
    v=slide.shapes.add_movie(str(path),0,0,P.slide_width,P.slide_height,poster_frame_image=str(poster),mime_type='video/mp4'); v.name='Film'
    for t in slide._element.findall(qn('p:timing')): slide._element.remove(t)
    slide._element.append(etree.fromstring(f'<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="5" presetID="1" presetClass="mediacall" presetSubtype="0" fill="hold" nodeType="clickEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:cmd type="call" cmd="playFrom(0.0)"><p:cBhvr><p:cTn id="6" dur="indefinite" fill="hold"/><p:tgtEl><p:spTgt spid="{v.shape_id}"/></p:tgtEl></p:cBhvr></p:cmd></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq><p:video><p:cMediaNode vol="80000"><p:cTn id="7" fill="hold" display="0"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{v.shape_id}"/></p:tgtEl></p:cMediaNode></p:video></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'))
def animate(slide,groups):
    n=[2]
    def nid(): n[0]+=1; return n[0]
    clicks=''
    for ids in groups:
        fx=''.join(f'<p:par><p:cTn id="{nid()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="{"clickEffect" if k==0 else "withEffect"}"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{s}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set><p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{nid()}" dur="500"/><p:tgtEl><p:spTgt spid="{s}"/></p:tgtEl></p:cBhvr></p:animEffect></p:childTnLst></p:cTn></p:par>' for k,s in enumerate(ids))
        clicks+=f'<p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="{nid()}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{fx}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
    slide._element.append(etree.fromstring(f'<p:timing xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{clicks}</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'))
for d in json.loads((H/'pptx.json').read_text(encoding='utf-8')):
    s=P.slides.add_slide(P.slide_layouts[5]); title=s.shapes.title; used=False
    _,rid=s.part.get_or_add_image_part(str(H/f'pptx-bg/{d["id"]}.jpg'))
    s._element.cSld.insert(0,etree.fromstring(f'<p:bg xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:bgPr><a:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>'))
    if d['id']=='film': film(s,H/'../../film/mohammeds-trip-draft.mp4',H/'bg/film.jpg')
    groups={}
    for it in d['items']:
        x,y,w,h=it['b']
        if it['t']=='box':
            q=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,E(x),E(y),E(w),E(h)); q.adjustments[0]=min(.5,it['rad']/min(w,h)); q.shadow.inherit=False
            if it['bg'][3]: q.fill.solid(); q.fill.fore_color.rgb=rgb(it['bg']); alpha(q.fill,it['bg'][3])
            else: q.fill.background()
            if it['bw'] and it['bc'][3]>0: q.line.color.rgb=rgb(it['bc']); q.line.width=Pt(it['bw']/2); q.line.dash_style=MSO_LINE.DASH if it['dash'] else None
            else: q.line.fill.background()
        elif it['t']=='line': q=s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT,E(x),E(y),E(x+w),E(y)); q.line.color.rgb=rgb(it['bc']); q.line.width=Pt(it['bw']/2)
        elif it['t']=='table':
            R=it['rows']; q=s.shapes.add_table(len(R),len(R[0]['c']),E(x),E(y),E(w),E(h)); t=q.table; t.horz_banding=False
            for j,c in enumerate(R[0]['c']): t.columns[j].width=E(c['w'])
            for i,r in enumerate(R):
                t.rows[i].height=E(r['h'])
                for j,c in enumerate(r['c']):
                    z=t.cell(i,j); z.fill.solid(); z.fill.fore_color.rgb=RGBColor(0x0B,0x11,0x1D); z.vertical_anchor=MSO_ANCHOR.MIDDLE; z.margin_left=E(34); put(z.text_frame,[dict(x=c['x'],f='Arial',size=c['size'],bold=c['bold'],col=c['col'])])
                    cell_lines(z)
        else:
            big=next(r for r in it['runs'] if r.get('x')); istitle=not used and big['f']=='Georgia' and big['size']>=60 and it['st']<0
            slack=0 if it['al']=='center' else 14; box=(E(x),E(y-(it['lh']-0)*0),E(w+slack),E(h))
            if istitle: q,used=title,True; q.left,q.top,q.width,q.height=box; s.shapes._spTree.append(q._element)
            else: q=s.shapes.add_textbox(*box)
            tf=q.text_frame; tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0; tf.vertical_anchor=MSO_ANCHOR.TOP; tf.word_wrap=it['lines']>1 or it['al']=='center' or istitle
            if istitle: tf.paragraphs[0].alignment=PP_ALIGN.LEFT
            put(tf,it['runs'],it['lh'],it['al'])
        if it['st']>=0: groups.setdefault(it['st'],[]).append(q.shape_id)
    if not used: title._element.getparent().remove(title._element); print('no title on',d['id'])
    if groups: animate(s,[groups[k] for k in sorted(groups)])
    if d['id'] in notes: s.notes_slide.notes_text_frame.text=notes[d['id']]
P.core_properties.title='Organization-Specific Voice Assistant Platform'; P.core_properties.author='Graduation project team'
P.save(H.parent/'Presentation.pptx'); print('saved',len(P.slides),'slides')
