package transport

import (
	"crypto/tls"
	"net/http"
	"time"
)

type Server struct{ http *http.Server }

func NewServer(addr string, h http.Handler) *Server {
	return &Server{&http.Server{Addr: addr, Handler: h, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 30 * time.Second, WriteTimeout: 30 * time.Second, IdleTimeout: 60 * time.Second, TLSConfig: &tls.Config{MinVersion: tls.VersionTLS12}}}
}
func (s *Server) Run(cert, key string) error { return s.http.ListenAndServeTLS(cert, key) }
