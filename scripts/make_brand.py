from PIL import Image, ImageDraw, ImageFont
import pathlib
out = pathlib.Path.home()/"workspace/wodbuster-integration/custom_components/wodbuster/brand"
S=1024
img=Image.new("RGBA",(S,S),(0,0,0,0)); d=ImageDraw.Draw(img)
d.rounded_rectangle([32,32,S-32,S-32],radius=200,fill=(17,20,24,255))
lime=(198,255,0,255); white=(245,247,250,255); grey=(70,78,88,255)
# calendar outline top
d.rounded_rectangle([252,150,772,430],radius=48,outline=white,width=34)
d.rectangle([252,150,772,250],fill=lime)
for x in (360,664):
    d.rounded_rectangle([x-22,105,x+22,215],radius=22,fill=white)
for cx in (360,512,664):
    for cy in (305,375):
        d.ellipse([cx-26,cy-26,cx+26,cy+26],fill=white if cx!=512 or cy!=305 else lime)
# dumbbell bottom
cy=690
d.rounded_rectangle([300,cy-34,724,cy+34],radius=34,fill=white)
for x,w,h in [(205,70,300),(285,58,220),(681,58,220),(749,70,300)]:
    d.rounded_rectangle([x,cy-h//2,x+w,cy+h//2],radius=30,fill=lime if w==70 else grey)
img.save(out/"icon@2x.png") if False else None
img.resize((512,512),Image.LANCZOS).save(out/"icon@2x.png")
img.resize((256,256),Image.LANCZOS).save(out/"icon.png")
# logo: icon + wordmark on transparent
for scale,name in [(1,"logo.png"),(2,"logo@2x.png")]:
    W,H=500*scale,200*scale
    logo=Image.new("RGBA",(W,H),(0,0,0,0))
    ic=img.resize((180*scale,180*scale),Image.LANCZOS)
    logo.alpha_composite(ic,(10*scale,10*scale))
    ld=ImageDraw.Draw(logo)
    try:
        font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",52*scale)
        small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",26*scale)
    except Exception:
        font=ImageFont.load_default(); small=font
    ld.text((210*scale,48*scale),"WodBuster",font=font,fill=(17,20,24,255))
    ld.text((212*scale,118*scale),"Gym booking",font=small,fill=(90,98,108,255))
    logo.save(out/name)
print([(p.name,Image.open(p).size,p.stat().st_size) for p in sorted(out.glob("*.png"))])
