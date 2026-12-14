package repository

import (
	"context"
	"correos/internal/domain"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"sync"
	"time"
)

type MailRepository interface {
	Save(context.Context, domain.Message) error
	FindByID(context.Context, string) (domain.Message, error)
	ListBox(context.Context, string, domain.Box) ([]domain.Message, error)
	HideCopy(context.Context, string, string) error
	MarkRead(context.Context, string, string) (bool, error)
	Visible(context.Context, string, string) bool
}
type state struct {
	Messages map[string]domain.Message  `json:"messages"`
	Hidden   map[string]map[string]bool `json:"hidden"`
	Read     map[string]map[string]bool `json:"read_by_user"`
}
type Store struct {
	mu   sync.Mutex
	path string
	data state
}

func New(path string) (*Store, error) {
	if path == "" {
		return nil, fmt.Errorf("MAIL_DATA requerido")
	}
	s := &Store{path: path, data: state{Messages: map[string]domain.Message{}, Hidden: map[string]map[string]bool{}, Read: map[string]map[string]bool{}}}
	b, e := os.ReadFile(path)
	if e == nil {
		if strings.HasSuffix(path, ".bak") {
			b, e = openBackup(path, b)
			if e != nil {
				return nil, e
			}
		}
		if e = json.Unmarshal(b, &s.data); e != nil {
			return nil, e
		}
		if s.data.Messages == nil || s.data.Hidden == nil {
			return nil, fmt.Errorf("almacenamiento inválido")
		}
		if s.data.Read == nil {
			s.data.Read = map[string]map[string]bool{}
		}
	} else if !os.IsNotExist(e) {
		return nil, e
	}
	return s, nil
}
func (s *Store) persist() error {
	if e := os.MkdirAll(filepath.Dir(s.path), 0700); e != nil {
		return e
	}
	b, e := json.Marshal(s.data)
	if e != nil {
		return e
	}
	f, e := os.CreateTemp(filepath.Dir(s.path), ".mail-")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	if _, e = f.Write(b); e != nil {
		f.Close()
		return e
	}
	if e = f.Sync(); e != nil {
		f.Close()
		return e
	}
	if e = f.Close(); e != nil {
		return e
	}
	return os.Rename(f.Name(), s.path)
}
func cloneMessage(m domain.Message) domain.Message {
	m.RecipientIDs = append([]string(nil), m.RecipientIDs...)
	m.Attachments = append([]domain.Attachment(nil), m.Attachments...)
	for i := range m.Attachments {
		m.Attachments[i].Data = append([]byte(nil), m.Attachments[i].Data...)
	}
	return m
}
func (s *Store) Save(_ context.Context, m domain.Message) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, ok := s.data.Messages[m.ID]; ok {
		return domain.ErrInvalid
	}
	m.Read = false
	s.data.Messages[m.ID] = cloneMessage(m)
	if e := s.persist(); e != nil {
		delete(s.data.Messages, m.ID)
		return e
	}
	return nil
}
func (s *Store) FindByID(_ context.Context, id string) (domain.Message, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	m, ok := s.data.Messages[id]
	if !ok {
		return m, domain.ErrNotFound
	}
	return cloneMessage(m), nil
}
func (s *Store) Visible(_ context.Context, u, id string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	m, ok := s.data.Messages[id]
	if !ok || s.data.Hidden[u][id] {
		return false
	}
	if m.SenderID == u {
		return true
	}
	for _, x := range m.RecipientIDs {
		if x == u {
			return true
		}
	}
	return false
}
func (s *Store) ListBox(_ context.Context, u string, b domain.Box) ([]domain.Message, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	out := []domain.Message{}
	for _, m := range s.data.Messages {
		if s.data.Hidden[u][m.ID] {
			continue
		}
		match := b == domain.Sent && m.SenderID == u
		if b == domain.Inbox {
			for _, x := range m.RecipientIDs {
				if x == u {
					match = true
				}
			}
		}
		if match {
			m.Read = b == domain.Inbox && s.data.Read[u][m.ID]
			m.Body = ""
			m.Attachments = nil
			m.RecipientIDs = append([]string(nil), m.RecipientIDs...)
			out = append(out, m)
		}
	}
	sort.Slice(out, func(i, j int) bool { return out[i].CreatedAt.After(out[j].CreatedAt) })
	return out, nil
}

// MarkRead registra la lectura por destinatario, sin afectar otras copias.
func (s *Store) MarkRead(_ context.Context, u, id string) (bool, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	m, ok := s.data.Messages[id]
	if !ok {
		return false, domain.ErrNotFound
	}
	recipient := false
	for _, x := range m.RecipientIDs {
		if x == u {
			recipient = true
			break
		}
	}
	if !recipient && m.SenderID != u {
		return false, domain.ErrDenied
	}
	if s.data.Hidden[u][id] {
		return false, domain.ErrNotFound
	}
	if !recipient {
		return false, nil
	}
	if s.data.Read[u][id] {
		return true, nil
	}
	if s.data.Read[u] == nil {
		s.data.Read[u] = map[string]bool{}
	}
	s.data.Read[u][id] = true
	if e := s.persist(); e != nil {
		delete(s.data.Read[u], id)
		return false, e
	}
	return true, nil
}
func (s *Store) HideCopy(_ context.Context, u, id string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	m, ok := s.data.Messages[id]
	if !ok {
		return domain.ErrNotFound
	}
	participant := m.SenderID == u
	for _, x := range m.RecipientIDs {
		participant = participant || x == u
	}
	if !participant {
		return domain.ErrDenied
	}
	if s.data.Hidden[u][id] {
		return domain.ErrNotFound
	}
	if s.data.Hidden[u] == nil {
		s.data.Hidden[u] = map[string]bool{}
	}
	s.data.Hidden[u][id] = true
	if e := s.persist(); e != nil {
		delete(s.data.Hidden[u], id)
		return e
	}
	return nil
}
func (s *Store) Backup() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	return s.backupLocked()
}
func (s *Store) backupLocked() error {
	if e := s.persist(); e != nil {
		return e
	}
	b, e := os.ReadFile(s.path)
	if e != nil {
		return e
	}
	b, e = sealBackup(s.path, b)
	if e != nil {
		return e
	}
	f, e := os.CreateTemp(filepath.Dir(s.path), ".backup-")
	if e != nil {
		return e
	}
	defer os.Remove(f.Name())
	if _, e = f.Write(b); e != nil {
		f.Close()
		return e
	}
	if e = f.Sync(); e != nil {
		f.Close()
		return e
	}
	if e = f.Close(); e != nil {
		return e
	}
	return os.Rename(f.Name(), s.path+".bak")
}

// BackupIfDue conserva un respaldo vigente, sin sustituirlo en cada arranque.
func (s *Store) BackupIfDue(maxAge time.Duration) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	info, e := os.Stat(s.path + ".bak")
	if e == nil && time.Since(info.ModTime()) < maxAge {
		return nil
	}
	if e != nil && !os.IsNotExist(e) {
		return e
	}
	return s.backupLocked()
}
func (s *Store) Restore() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	b, e := os.ReadFile(s.path + ".bak")
	if e != nil {
		return e
	}
	b, e = openBackup(s.path, b)
	if e != nil {
		return e
	}
	var restored state
	if e = json.Unmarshal(b, &restored); e != nil {
		return e
	}
	if restored.Messages == nil || restored.Hidden == nil {
		return fmt.Errorf("respaldo inválido")
	}
	if restored.Read == nil {
		restored.Read = map[string]map[string]bool{}
	}
	old := s.data
	s.data = restored
	if e = s.persist(); e != nil {
		s.data = old
		return e
	}
	return nil
}
