package mail

import (
	"context"
	"correos/internal/domain"
	"correos/internal/repository"
	"correos/internal/session"
	"errors"
	"path/filepath"
	"testing"
	"time"
)

type directory struct{}

func (directory) Exists(_ context.Context, _ string, id string) error {
	if id == "b" {
		return nil
	}
	return domain.ErrNotFound
}
func TestInvalidInputAndAuthorization(t *testing.T) {
	c := context.Background()
	r, e := repository.New(filepath.Join(t.TempDir(), "db.json"))
	if e != nil {
		t.Fatal(e)
	}
	s := New(r, ParticipantAuthorizer{}, directory{})
	a := session.Principal{UserID: "a"}
	if _, e = s.Send(c, a, "", domain.MessageInput{RecipientIDs: []string{"no"}, Subject: "s", Body: "b"}); !errors.Is(e, domain.ErrInvalid) {
		t.Fatalf("esperado inválido: %v", e)
	}
	m, e := s.Send(c, a, "", domain.MessageInput{RecipientIDs: []string{"b"}, Subject: "s", Body: "b"})
	if e != nil {
		t.Fatal(e)
	}
	if _, e = s.Read(c, session.Principal{UserID: "c", Role: "admin"}, m.ID); !errors.Is(e, domain.ErrDenied) {
		t.Fatalf("esperado denegado: %v", e)
	}
	t.Log("Destinatario inexistente rechazado; administrador no participante denegado")
}

// CP-23: production limiter, clock controlled only within this test.
func TestRateWindowAndUserIsolation(t *testing.T) {
	c := context.Background()
	r, e := repository.New(filepath.Join(t.TempDir(), "db.json"))
	if e != nil {
		t.Fatal(e)
	}
	s := New(r, ParticipantAuthorizer{}, directory{})
	now := time.Unix(1000, 0)
	s.now = func() time.Time { return now }
	in := domain.MessageInput{RecipientIDs: []string{"b"}, Subject: "s", Body: "b"}
	send := func(user string) error { _, e := s.Send(c, session.Principal{UserID: user}, "", in); return e }
	for i := 0; i < 20; i++ {
		if e := send("a"); e != nil {
			t.Fatal(e)
		}
	}
	if e := send("a"); !errors.Is(e, domain.ErrRate) {
		t.Fatalf("21: %v", e)
	}
	if e := send("other"); e != nil {
		t.Fatalf("isolation: %v", e)
	}
	now = now.Add(60*time.Second - time.Nanosecond)
	if e := send("a"); !errors.Is(e, domain.ErrRate) {
		t.Fatalf("before 60s: %v", e)
	}
	now = now.Add(time.Nanosecond)
	if e := send("a"); e != nil {
		t.Fatalf("at 60s: %v", e)
	}
	t.Log("20 accepted; 21 denied; another sender accepted; 59.999999999s denied; 60s accepted (controlled clock)")
}
