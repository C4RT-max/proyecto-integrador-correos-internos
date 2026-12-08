package ui

import (
	"bytes"
	"context"
	"correos/internal/authclient"
	"correos/internal/client"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
)

func TestEOFRevokesSessionAndKeepsPasswordSpaces(t *testing.T) {
	var logout atomic.Bool
	srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch r.URL.Path {
		case "/auth/login":
			var in authclient.LoginInput
			if e := json.NewDecoder(r.Body).Decode(&in); e != nil || in.Password != "  clave  " {
				w.WriteHeader(401)
				return
			}
			w.Write([]byte(`{"token":"test"}`))
		case "/auth/logout":
			logout.Store(true)
			w.Write([]byte(`{"status":"ok"}`))
		default:
			w.WriteHeader(404)
		}
	}))
	defer srv.Close()
	auth, e := authclient.New(srv.URL, srv.Client())
	if e != nil {
		t.Fatal(e)
	}
	api, e := client.New(srv.URL, srv.Client(), auth)
	if e != nil {
		t.Fatal(e)
	}
	// Test uses the same non-interactive stdin mode as the integration script.
	var out bytes.Buffer
	if e = New(api, strings.NewReader("a\n  clave  \n"), &out).Run(context.Background()); e != nil {
		t.Fatal(e)
	}
	if !logout.Load() || api.Active() {
		t.Fatalf("sesión no revocada al terminar entrada: %s", out.String())
	}
}
