from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'docs'
w,h=1800,1190
im=Image.new('RGB',(w,h),'white');d=ImageDraw.Draw(im)
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; bold='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
f=ImageFont.truetype(font,24); small=ImageFont.truetype(font,21); b=ImageFont.truetype(bold,24)
xs=[180,540,900,1260,1620]; labs=['Usuario','Cliente Go','Servidor Go','FastAPI','Datos privados']
for x,l in zip(xs,labs):
 d.rounded_rectangle((x-145,20,x+145,80),radius=12,fill='#e9f1f8',outline='#36546e',width=2);d.text((x,50),l,font=b,fill='#172a3a',anchor='mm')
 for y in range(80,1175,20):d.line((x,y,x,min(y+12,1175)),fill='#a1aeb9',width=2)
def arrow(a,b_,y,t,ret=False):
 x,z=xs[a],xs[b_];color='#294a65';
 if ret:
  sign=1 if z>x else -1
  for i in range(0,abs(z-x),18):d.line((x+sign*i,y,x+sign*min(i+11,abs(z-x)),y),fill=color,width=2)
 else:d.line((x,y,z,y),fill=color,width=3)
 sign=1 if z>x else -1;d.polygon([(z,y),(z-sign*14,y-8),(z-sign*14,y+8)],fill=color)
 d.text(((x+z)//2,y-7),t,font=small,fill='#233748',anchor='ms',stroke_width=3,stroke_fill='white')
def frame(top,bottom,divs):
 d.rectangle((20,top,w-20,bottom),outline='#5b6e7e',width=2);d.rectangle((20,top,100,top+35),fill='#e9f1f8',outline='#5b6e7e',width=2);d.text((60,top+17),'alt',font=b,fill='#233748',anchor='mm')
 for y,t in divs:
  if y!=top:d.line((20,y,w-20,y),fill='#a1aeb9',width=2)
  d.text((110,y+6),t,font=b,fill='#233748',stroke_width=2,stroke_fill='white')
arrow(0,1,118,'ID + contraseña');arrow(1,3,162,'POST /auth/login · HTTPS')
frame(190,495,[(190,'[Credenciales correctas]'),(280,'[Credenciales incorrectas / bloqueo]'),(390,'[FastAPI no responde]')]);arrow(3,1,260,'200 token en memoria',True);arrow(3,1,349,'401 / 429 sin token',True);arrow(1,0,379,'Error; reintentar',True);arrow(1,0,460,'Aviso; cliente sigue activo',True)
arrow(0,1,540,'Consultar bandeja');arrow(1,2,590,'GET /inbox + token');arrow(2,3,638,'POST /auth/validate')
frame(667,1160,[(667,'[Sesión válida]'),(885,'[Sesión vencida / revocada]'),(1030,'[FastAPI no responde]')]);arrow(3,2,739,'200 Principal',True);arrow(2,4,780,'Consulta autorizada');arrow(4,2,823,'Datos propios',True);arrow(2,1,865,'200 mensajes',True);arrow(3,2,952,'401',True);arrow(2,1,984,'401 sin datos',True);arrow(1,0,1015,'Borra token',True);arrow(2,1,1102,'503 sin datos',True);arrow(1,0,1140,'Aviso; no cierra',True)
im.save(p/'diagrama-secuencia.png')
