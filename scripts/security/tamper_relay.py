"""Alteración deliberada de un registro TLS en un proxy local de pruebas."""
import socket,threading
from tls_relay import TLSRelay
class TamperRelay(TLSRelay):
 def __init__(self,listen,target):
  self.changed=False
  super().__init__(listen,target)
 def forward(self,client):
  def exact(s,n):
   b=b''
   while len(b)<n:
    part=s.recv(n-len(b))
    if not part:raise OSError('fin de conexión')
    b+=part
   return b
  def pump(src,dst,alter=False):
   try:
    while not self.stop.is_set():
     header=exact(src,5);payload=bytearray(exact(src,int.from_bytes(header[3:5],'big')))
     if alter and header[0]==23 and payload and not self.changed:payload[-1]^=1;self.changed=True
     dst.sendall(header+payload)
   except OSError:
    try:dst.shutdown(socket.SHUT_RDWR)
    except OSError:pass
  try:
   with client,socket.create_connection(('127.0.0.1',self.target),timeout=4) as server:
    t=threading.Thread(target=pump,args=(server,client),daemon=True);t.start();pump(client,server,True);t.join(timeout=5)
  except OSError:pass
