package client

import (
	"context"
	"correos/internal/authclient"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestSessionExpiredClearsToken(t *testing.T) {
	srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if r.URL.Path == "/auth/login" {
			fmt.Fprint(w, `{"token":"test"}`)
			return
		}
		w.WriteHeader(401)
		fmt.Fprint(w, `{"error":"sesión vencida"}`)
	}))
	defer srv.Close()
	a, e := authclient.New(srv.URL, srv.Client())
	if e != nil {
		t.Fatal(e)
	}
	c, e := New(srv.URL, srv.Client(), a)
	if e != nil {
		t.Fatal(e)
	}
	if e = c.Login(context.Background(), authclient.LoginInput{UserID: "a", Password: "demo"}); e != nil {
		t.Fatal(e)
	}
	if _, e = c.ListInbox(context.Background()); e == nil || c.Active() {
		t.Fatal("401 debe limpiar token")
	}
	t.Log("401 elimina token del cliente; vuelve al login")
}

func TestRedirectNotSuccess(t *testing.T) {
	srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/auth/login" {
			fmt.Fprint(w, `{"token":"test"}`)
			return
		}
		w.WriteHeader(302)
	}))
	defer srv.Close()
	h := srv.Client()
	h.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
	a, e := authclient.New(srv.URL, h)
	if e != nil {
		t.Fatal(e)
	}
	c, e := New(srv.URL, h, a)
	if e != nil {
		t.Fatal(e)
	}
	if e = c.Login(context.Background(), authclient.LoginInput{}); e != nil {
		t.Fatal(e)
	}
	if e = c.Delete(context.Background(), "1"); e == nil {
		t.Fatal("redirección no es éxito")
	}
}
