package main

import (
	"context"
	"correos/internal/authclient"
	"correos/internal/client"
	"correos/internal/config"
	"correos/internal/ui"
	"log"
	"os"
)

func main() {
	c := config.Load()
	h, e := config.HTTPClient(c.CA)
	if e != nil {
		log.Fatal(e)
	}
	a, e := authclient.New(c.AuthURL, h)
	if e != nil {
		log.Fatal(e)
	}
	api, e := client.New(c.ServerURL, h, a)
	if e != nil {
		log.Fatal(e)
	}
	if e = ui.New(api, os.Stdin, os.Stdout).Run(context.Background()); e != nil {
		log.Fatal(e)
	}
}
