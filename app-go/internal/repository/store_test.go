package repository

import (
	"context"
	"correos/internal/domain"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestPersistenceAndCopies(t *testing.T) {
	c := context.Background()
	p := filepath.Join(t.TempDir(), "mail.json")
	s, e := New(p)
	if e != nil {
		t.Fatal(e)
	}
	m := domain.Message{ID: "1", SenderID: "a", RecipientIDs: []string{"b"}, Subject: "prueba"}
	if e = s.Save(c, m); e != nil {
		t.Fatal(e)
	}
	if e = s.HideCopy(c, "b", "1"); e != nil {
		t.Fatal(e)
	}
	s, e = New(p)
	if e != nil {
		t.Fatal(e)
	}
	a, e := s.ListBox(c, "a", domain.Sent)
	if e != nil || len(a) != 1 {
		t.Fatalf("remitente: %v %v", a, e)
	}
	b, e := s.ListBox(c, "b", domain.Inbox)
	if e != nil || len(b) != 0 {
		t.Fatalf("destinatario: %v %v", b, e)
	}
	t.Log("Persistencia tras reapertura; copia del remitente conservada")
}
func TestBackupIsolated(t *testing.T) {
	c := context.Background()
	p := filepath.Join(t.TempDir(), "mail.json")
	s, e := New(p)
	if e != nil {
		t.Fatal(e)
	}
	if e = s.Save(c, domain.Message{ID: "b"}); e != nil {
		t.Fatal(e)
	}
	start := time.Now()
	if e = s.Backup(); e != nil {
		t.Fatal(e)
	}
	r, e := New(p + ".bak")
	if e != nil {
		t.Fatal(e)
	}
	if _, e = r.FindByID(c, "b"); e != nil {
		t.Fatal(e)
	}
	t.Logf("Copia recién creada, reapertura aislada en %s", time.Since(start))
}
func TestBackupSchedule(t *testing.T) {
	p := filepath.Join(t.TempDir(), "db.json")
	s, e := New(p)
	if e != nil {
		t.Fatal(e)
	}
	if e = s.BackupIfDue(23 * time.Hour); e != nil {
		t.Fatal(e)
	}
	old := time.Now().Add(-24 * time.Hour)
	if e = os.Chtimes(p+".bak", old, old); e != nil {
		t.Fatal(e)
	}
	if e = s.BackupIfDue(23 * time.Hour); e != nil {
		t.Fatal(e)
	}
	info, e := os.Stat(p + ".bak")
	if e != nil {
		t.Fatal(e)
	}
	if time.Since(info.ModTime()) > time.Minute {
		t.Fatal("respaldo no renovado")
	}
	t.Logf("Respaldo con antigüedad simulada 24 h renovado: edad %s", time.Since(info.ModTime()))
}
