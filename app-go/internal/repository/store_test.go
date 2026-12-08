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

func TestStoreDoesNotExposeMutableData(t *testing.T) {
	c := context.Background()
	s, e := New(filepath.Join(t.TempDir(), "mail.json"))
	if e != nil {
		t.Fatal(e)
	}
	m := domain.Message{ID: "1", SenderID: "a", RecipientIDs: []string{"b"}, Attachments: []domain.Attachment{{Name: "f", Data: []byte("abc")}}}
	if e = s.Save(c, m); e != nil {
		t.Fatal(e)
	}
	m.RecipientIDs[0] = "c"
	m.Attachments[0].Data[0] = 'X'
	got, e := s.FindByID(c, "1")
	if e != nil {
		t.Fatal(e)
	}
	if got.RecipientIDs[0] != "b" || string(got.Attachments[0].Data) != "abc" {
		t.Fatal("mutación externa")
	}
	got.Attachments[0].Data[0] = 'Y'
	got.RecipientIDs[0] = "z"
	got, e = s.FindByID(c, "1")
	if e != nil || string(got.Attachments[0].Data) != "abc" || got.RecipientIDs[0] != "b" {
		t.Fatal("lectura modifica almacén")
	}
	if s.Visible(c, "z", "1") || s.Visible(c, "a", "no") {
		t.Fatal("visibilidad incorrecta")
	}
	if e = s.HideCopy(c, "z", "1"); e != domain.ErrDenied {
		t.Fatal(e)
	}
	if e = s.HideCopy(c, "b", "1"); e != nil {
		t.Fatal(e)
	}
	if e = s.HideCopy(c, "b", "1"); e != domain.ErrNotFound {
		t.Fatal(e)
	}
}

func TestReadStatusPersistenceAndIsolation(t *testing.T) {
	c := context.Background()
	p := filepath.Join(t.TempDir(), "db.json")
	s, err := New(p)
	if err != nil {
		t.Fatal(err)
	}
	if err := s.Save(c, domain.Message{ID: "1", SenderID: "a", RecipientIDs: []string{"b", "c"}}); err != nil {
		t.Fatal(err)
	}
	if v, err := s.MarkRead(c, "a", "1"); err != nil || v {
		t.Fatalf("remitente: %v %v", v, err)
	}
	if _, err := s.MarkRead(c, "x", "1"); err != domain.ErrDenied {
		t.Fatal(err)
	}
	if v, err := s.MarkRead(c, "b", "1"); err != nil || !v {
		t.Fatalf("lectura: %v %v", v, err)
	}
	s, err = New(p)
	if err != nil {
		t.Fatal(err)
	}
	for _, user := range []string{"b", "c"} {
		rows, err := s.ListBox(c, user, domain.Inbox)
		if err != nil || len(rows) != 1 || rows[0].Read != (user == "b") {
			t.Fatalf("%s: %v %v", user, rows, err)
		}
	}
	if err := s.HideCopy(c, "b", "1"); err != nil {
		t.Fatal(err)
	}
	if _, err := s.MarkRead(c, "b", "1"); err != domain.ErrNotFound {
		t.Fatal(err)
	}
	t.Log("Lectura persistente por destinatario; copias independientes")
}

func TestBackupPreservesRecentAndRestoresReadState(t *testing.T) {
	c := context.Background()
	p := filepath.Join(t.TempDir(), "db.json")
	s, e := New(p)
	if e != nil {
		t.Fatal(e)
	}
	if e = s.Save(c, domain.Message{ID: "1", SenderID: "a", RecipientIDs: []string{"b"}}); e != nil {
		t.Fatal(e)
	}
	if _, e = s.MarkRead(c, "b", "1"); e != nil {
		t.Fatal(e)
	}
	if e = s.Backup(); e != nil {
		t.Fatal(e)
	}
	before, e := os.ReadFile(p + ".bak")
	if e != nil {
		t.Fatal(e)
	}
	if e = s.HideCopy(c, "b", "1"); e != nil {
		t.Fatal(e)
	}
	if e = s.BackupIfDue(23 * time.Hour); e != nil {
		t.Fatal(e)
	}
	after, e := os.ReadFile(p + ".bak")
	if e != nil || string(before) != string(after) {
		t.Fatal("recent backup overwritten", e)
	}
	if e = s.Restore(); e != nil {
		t.Fatal(e)
	}
	s, e = New(p)
	if e != nil {
		t.Fatal(e)
	}
	rows, e := s.ListBox(c, "b", domain.Inbox)
	if e != nil || len(rows) != 1 || !rows[0].Read {
		t.Fatal("read state not restored", rows, e)
	}
	if e = os.WriteFile(p+".bak", []byte("invalid"), 0600); e != nil {
		t.Fatal(e)
	}
	if e = s.Restore(); e == nil {
		t.Fatal("accepted corrupt backup")
	}
	rows, e = s.ListBox(c, "b", domain.Inbox)
	if e != nil || len(rows) != 1 || !rows[0].Read {
		t.Fatal("corrupt backup changed data", e)
	}
	t.Log("Recent backup retained; restored read state survives reopen; corrupt backup leaves live data intact")
}
