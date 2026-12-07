package mail

import (
	"context"
	"correos/internal/domain"
	"correos/internal/repository"
	"correos/internal/session"
	"errors"
	"path/filepath"
	"testing"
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
