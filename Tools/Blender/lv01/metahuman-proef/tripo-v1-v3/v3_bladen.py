"""Maakt overzicht.png (negen standen, Epics rig) en vergelijk_proefrig_epic.png (proefrig naast Epics rig) uit de beelden van v3_render.py."""
from PIL import Image, ImageDraw, ImageFont
B=r"C:\Users\Gebruiker\Claude projects\LV01-personage\metahuman\tripo_v1\v3"; T=B+r"\tussenstappen"; f=lambda n:ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf",n); GR=(24,24,26); WIT=(235,235,235)
N=dict(neutraal="Neutraal",ogen_dicht_alleen_blink="Ogen dicht, alleen eyeBlink",ogen_dicht="Ogen dicht, met eyeLowerLidUp",mond_open_aa="Mond open",wenkbrauwen_omlaag="Wenkbrauwen omlaag",rustuitdrukking="Rustuitdrukking",glimlach="Glimlach",oo='"Oo"',kijkt_links="Kijkt naar links")
def overzicht():
    s=440; im=Image.new("RGB",(3*(3*s+20)+20,3*(s+60)+90),GR); d=ImageDraw.Draw(im); d.text((24,20),"Hoofd LV01 (v3) met Epics gezichtsrig: gewrichten en blendshapes, nagerekend met rig.py en gecontroleerd tegen Unreal",font=f(36),fill=WIT)
    for i,(n,t) in enumerate(N.items()):
        x=20+(i%3)*(3*s+20); y=80+(i//3)*(s+60); d.text((x+6,y+4),t,font=f(28),fill=WIT)
        for j,w in enumerate(("voor","driekwart_rechts","profiel_rechts")): im.paste(Image.open(f"{B}\\{n}_{w}.png").resize((s,s),Image.LANCZOS),(x+j*s,y+46))
    im.save(B+r"\overzicht.png")
def vergelijk():
    s=620; R=[("ogen_dicht_alleen_blink","ogen","Ogen dicht, alleen eyeBlink"),("mond_open_aa","mond","Mond open"),("glimlach","mond","Glimlach")]; im=Image.new("RGB",(4*s+80,3*(s+60)+100),GR); d=ImageDraw.Draw(im)
    for x,t in((20,"Proefrig (eigen lokale benadering)"),(60+2*s,"Epics rig")): d.text((x+4,16),t,font=f(38),fill=WIT)
    for i,(n,w,t) in enumerate(R):
        y=70+i*(s+60); d.text((24,y+6),t,font=f(30),fill=WIT)
        for x,a,b in((20,T+f"\\proefrig_{n}_voor.png",T+f"\\detail_proef_{n}_{w}.png"),(60+2*s,B+f"\\{n}_voor.png",T+f"\\detail_epic_{n}_{w}.png")):
            for j,p in enumerate((a,b)): im.paste(Image.open(p).resize((s,s),Image.LANCZOS),(x+j*s,y+50))
    im.save(B+r"\vergelijk_proefrig_epic.png")
overzicht(); vergelijk()
