package gui

import (
	"context"
	"correos/internal/authclient"
	"correos/internal/domain"
	"net/http/httptest"
	"net/url"
	"strings"
	"testing"
)

type fakeClient struct{ active bool }

func (f *fakeClient) Login(context.Context, authclient.LoginInput) error        { f.active = true; return nil }
func (f *fakeClient) Logout(context.Context) error                              { f.active = false; return nil }
func (f *fakeClient) Active() bool                                              { return f.active }
func (f *fakeClient) ListInbox(context.Context) ([]domain.Message, error)       { return nil, nil }
func (f *fakeClient) ListSent(context.Context) ([]domain.Message, error)        { return nil, nil }
func (f *fakeClient) Send(context.Context, domain.MessageInput) (string, error) { return "id", nil }
func (f *fakeClient) Read(context.Context, string) (domain.Message, error) {
	return domain.Message{}, nil
}
func (f *fakeClient) Delete(context.Context, string) error { return nil }
func (f *fakeClient) Download(context.Context, string, int) (domain.Attachment, error) {
	return domain.Attachment{}, nil
}

func TestLoopbackRequired(t *testing.T) {
	for _, host := range []string{"0.0.0.0:8080", "192.168.1.2:8080", "localhost:8080", "invalid"} {
		if _, e := New(&fakeClient{}, host, "https://server"); e == nil {
			t.Fatal(host)
		}
	}
}
func TestOriginAndCSRF(t *testing.T) {
	a, _ := New(&fakeClient{}, "127.0.0.1:8080", "https://server")
	for _, tc := range []struct {
		origin, csrf, host string
		status             int
	}{
		{"http://127.0.0.1:8080", a.csrf, a.host, 303},
		{"http://evil.example", a.csrf, a.host, 403},
		{"null", a.csrf, a.host, 403},
		{"http://127.0.0.1:8080", "invalid", a.host, 403},
		{"http://127.0.0.1:8080", a.csrf, "evil.example", 403},
	} {
		req := httptest.NewRequest("POST", "http://"+a.host+"/login", strings.NewReader(url.Values{"csrf": {tc.csrf}, "user": {"test"}, "password": {"test"}}.Encode()))
		req.Host = tc.host
		req.Header.Set("Origin", tc.origin)
		req.Header.Set("Content-Type", "application/x-www-form-urlencoded")
		w := httptest.NewRecorder()
		a.ServeHTTP(w, req)
		if w.Code != tc.status {
			t.Fatalf("origin %s: got %d", tc.origin, w.Code)
		}
		if w.Header().Get("Referrer-Policy") != "same-origin" {
			t.Fatal("Browser form Origin must be preserved")
		}
	}
}
func TestNoSessionAndInstanceIsolation(t *testing.T) {
	first, _ := New(&fakeClient{active: true}, "127.0.0.1:8080", "https://server")
	second, _ := New(&fakeClient{}, "127.0.0.1:8081", "https://server")
	if first.csrf == second.csrf {
		t.Fatal("CSRF shared")
	}
	req := httptest.NewRequest("GET", "http://127.0.0.1:8081/inbox", nil)
	w := httptest.NewRecorder()
	second.ServeHTTP(w, req)
	if !strings.Contains(w.Body.String(), "Inicie sesión para continuar") || strings.Contains(w.Body.String(), "Mensajes disponibles") {
		t.Fatal("Unauthenticated data exposed")
	}
}
