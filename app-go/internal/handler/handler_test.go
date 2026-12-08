package handler

import (
	"context"
	"correos/internal/session"
	"net/http/httptest"
	"strings"
	"testing"
)

type validSession struct{}

func (validSession) Validate(context.Context, string) (session.Principal, error) {
	return session.Principal{UserID: "a", Role: "employee"}, nil
}
func TestRejectExtraJSON(t *testing.T) {
	h := New(nil, validSession{}, nil)
	for _, b := range []string{`{} {}`, `{"unknown":1}`, `{} garbage`} {
		r := httptest.NewRequest("POST", "/messages", strings.NewReader(b))
		r.Header.Set("Authorization", "Bearer x")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 400 {
			t.Errorf("%q: %d", b, w.Code)
		}
	}
}
func TestRejectMalformedBearer(t *testing.T) {
	h := New(nil, nil, nil)
	for _, v := range []string{"", "Bearer ", "Basic x", "Bearer x y"} {
		r := httptest.NewRequest("GET", "/inbox", nil)
		r.Header.Set("Authorization", v)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 401 {
			t.Errorf("%q: %d", v, w.Code)
		}
	}
}
