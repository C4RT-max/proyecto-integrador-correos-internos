"""Asistente local separado del cliente de correo; solo biblioteca estándar."""
import argparse
import json
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from model import Study, TASKS


def serve(study, port=38081):
    token=secrets.token_urlsafe(32); host=f'127.0.0.1:{port}'
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def reply(self,code,body,kind='application/json; charset=utf-8'):
            content=body.encode();self.send_response(code)
            for k,v in {'Content-Type':kind,'Content-Length':str(len(content)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"}.items():self.send_header(k,v)
            self.end_headers();self.wfile.write(content)
        def do_GET(self):
            if self.headers.get('Host')!=host:return self.reply(403,'{}')
            if self.path=='/':return self.reply(200,(Path(__file__).parent/'index.html').read_text(),'text/html; charset=utf-8')
            if self.path in ('/app.js','/style.css'):
                return self.reply(200,(Path(__file__).parent/self.path[1:]).read_text(),'text/javascript' if self.path.endswith('.js') else 'text/css')
            if self.path=='/state':return self.reply(200,json.dumps({'csrf':token,'tasks':TASKS,'data':study.export(),'active':{k:v for k,v in (study.active or {}).items() if k!='start'}},ensure_ascii=False))
            if self.path=='/export.json':return self.reply(200,json.dumps(study.export(),ensure_ascii=False,indent=2))
            if self.path=='/export.csv':return self.reply(200,study.csv(),'text/csv; charset=utf-8')
            self.reply(404,'{}')
        def do_POST(self):
            if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or not secrets.compare_digest(self.headers.get('X-CSRF',''),token):return self.reply(403,'{}')
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=8192:raise ValueError('Solicitud demasiado grande o vacía.')
                data=json.loads(self.rfile.read(n))
                if not isinstance(data,dict):raise ValueError('Objeto JSON requerido.')
                if self.path=='/begin':study.begin(data)
                elif self.path=='/stop':study.stop(data.get('abandoned',False))
                elif self.path=='/save':study.save(data)
                else:return self.reply(404,'{}')
                self.reply(200,'{}')
            except (ValueError,KeyError,TypeError) as e:self.reply(400,json.dumps({'error':str(e)},ensure_ascii=False))
    server=HTTPServer(('127.0.0.1',port),Handler); server.timeout=1
    print(f'Asistente: http://{host} | {study.export()["mode"]}',flush=True)
    try:server.serve_forever()
    finally:server.server_close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--simulation',action='store_true');p.add_argument('--port',type=int,default=38081);a=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    serve(Study(root/'runtime/evaluation'/('simulation' if a.simulation else 'real'),a.simulation),a.port)
