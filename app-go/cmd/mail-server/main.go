package main

import (
	"correos/internal/authclient"
	"correos/internal/config"
	"correos/internal/handler"
	"correos/internal/mail"
	"correos/internal/repository"
	"correos/internal/transport"
	"log"
	"time"
)

func main() {
	c := config.Load()
	if c.Listen == "" || c.Cert == "" || c.Key == "" {
		log.Fatal("Configure MAIL_LISTEN, TLS_CERT y TLS_KEY")
	}
	h, e := config.HTTPClient(c.CA)
	if e != nil {
		log.Fatal(e)
	}
	a, e := authclient.New(c.AuthURL, h)
	if e != nil {
		log.Fatal(e)
	}
	r, e := repository.New(c.DataPath)
	if e != nil {
		log.Fatal(e)
	}
	if e := r.BackupIfDue(23 * time.Hour); e != nil {
		log.Printf("Respaldo inicial: %v", e)
	}
	go func() {
		tick := time.NewTicker(time.Hour)
		defer tick.Stop()
		for range tick.C {
			if e := r.BackupIfDue(23 * time.Hour); e != nil {
				log.Printf("Respaldo periódico: %v", e)
			}
		}
	}()
	s := transport.NewServer(c.Listen, handler.New(mail.New(r, mail.ParticipantAuthorizer{}, a), a, r))
	log.Printf("Servidor HTTPS %s; datos privados %s", c.Listen, c.DataPath)
	log.Fatal(s.Run(c.Cert, c.Key))
}
