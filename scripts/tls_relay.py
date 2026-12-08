"""Transparent local TCP relay. Captures actual TLS stream bytes, never decrypts them.
Not a pcap: no IP/TCP headers, no TLS keys, no simulation of a second machine.
"""
import socket, threading, select
class TLSRelay:
 def __init__(self,listen,target):
  self.target=target;self.data=bytearray();self.lock=threading.Lock();self.stop=threading.Event()
  self.sock=socket.socket();self.sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
  self.sock.bind(('127.0.0.1',listen));self.sock.listen();self.sock.settimeout(.2)
  self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
 def run(self):
  while not self.stop.is_set():
   try:conn,_=self.sock.accept()
   except socket.timeout:continue
   except OSError:return
   threading.Thread(target=self.forward,args=(conn,),daemon=True).start()
 def forward(self,client):
  try:
   with client,socket.create_connection(('127.0.0.1',self.target),timeout=3) as server:
    while not self.stop.is_set():
     ready,_,_=select.select([client,server],[],[],.2)
     for src in ready:
      data=src.recv(65536)
      if not data:return
      with self.lock:self.data.extend(data)
      (server if src is client else client).sendall(data)
  except OSError:pass
 def close(self):
  self.stop.set();self.sock.close();self.thread.join(timeout=1)
  with self.lock:return bytes(self.data)
