"""Arranque FastAPI con TLS 1.3 mínimo; conserva el contrato HTTP del servicio."""
import os, ssl
import uvicorn
if __name__=='__main__':
    config=uvicorn.Config('main:app',host=os.environ.get('AUTH_LISTEN_HOST','127.0.0.1'),port=int(os.environ.get('AUTH_LISTEN_PORT','9443')),ssl_certfile=os.environ['AUTH_TLS_CERT'],ssl_keyfile=os.environ['AUTH_TLS_KEY'],access_log=False)
    config.load()
    config.ssl.minimum_version=ssl.TLSVersion.TLSv1_3
    uvicorn.Server(config).run()
