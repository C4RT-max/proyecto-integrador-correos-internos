package config

import (
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestCheckURL(t *testing.T) {
	for _, v := range []string{"http://localhost", "https://", "https://user:pw@localhost", "https://localhost/path", "https://localhost?x=1", "https://localhost#x"} {
		if CheckURL(v) == nil {
			t.Errorf("aceptó URL inválida %s", v)
		}
	}
	if e := CheckURL("https://127.0.0.1:8443/"); e != nil {
		t.Fatal(e)
	}
}
func TestRedirectsDisabled(t *testing.T) {
	c, e := HTTPClient("")
	if e != nil {
		t.Fatal(e)
	}
	if c.CheckRedirect(nil, nil) != http.ErrUseLastResponse {
		t.Fatal("no debe seguir redirecciones")
	}
}

func TestHTTPClientRejectsUntrustedCertificate(t *testing.T) {
	srv := httptest.NewTLSServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(200) }))
	defer srv.Close()
	c, e := HTTPClient("")
	if e != nil {
		t.Fatal(e)
	}
	if response, e := c.Get(srv.URL); e == nil {
		response.Body.Close()
		t.Fatal("untrusted certificate accepted")
	}
	t.Log("Production Go HTTPClient rejects untrusted TLS certificate")
}
