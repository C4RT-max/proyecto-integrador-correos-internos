package main

import (
	"context"
	"correos/internal/authclient"
	"correos/internal/client"
	"correos/internal/config"
	"correos/internal/gui"
	"crypto/tls"
	"errors"
	"log"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func main() {
	c := config.Load()
	h, e := config.HTTPClient(c.CA)
	if e != nil {
		log.Fatal(e)
	}
	auth, e := authclient.New(c.AuthURL, h)
	if e != nil {
		log.Fatal(e)
	}
	api, e := client.New(c.ServerURL, h, auth)
	if e != nil {
		log.Fatal(e)
	}
	address := os.Getenv("GUI_LISTEN")
	if address == "" {
		log.Fatal("Configure GUI_LISTEN en .env")
	}
	app, e := gui.New(api, address, c.ServerURL)
	if e != nil {
		log.Fatal(e)
	}
	s := &http.Server{Addr: address, Handler: app, ReadHeaderTimeout: 5 * time.Second, ReadTimeout: 30 * time.Second, WriteTimeout: 90 * time.Second, IdleTimeout: 60 * time.Second}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	done := make(chan error, 1)
	scheme := "http"
	cert, key := os.Getenv("GUI_TLS_CERT"), os.Getenv("GUI_TLS_KEY")
	if cert != "" || key != "" {
		if cert == "" || key == "" {
			log.Fatal("Configure GUI_TLS_CERT y GUI_TLS_KEY juntos")
		}
		scheme = "https"
		s.TLSConfig = &tls.Config{MinVersion: tls.VersionTLS13}
		go func() { done <- s.ListenAndServeTLS(cert, key) }()
	} else {
		go func() { done <- s.ListenAndServe() }()
	}
	log.Printf("Interfaz: %s://%s (solo en este equipo); servidor: %s", scheme, address, c.ServerURL)
	select {
	case e = <-done:
		if !errors.Is(e, http.ErrServerClosed) {
			log.Fatal(e)
		}
	case <-ctx.Done():
		c, cancel := context.WithTimeout(context.Background(), 15*time.Second)
		defer cancel()
		if e = s.Shutdown(c); e != nil {
			log.Print(e)
		}
		if e = app.Close(c); e != nil {
			log.Printf("Cierre de sesión: %v", e)
		}
	}
}
