package repository

import (
	"context"
	"correos/internal/domain"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"sync"
	"time"
)

type MailRepository interface {
	Save(context.Context, domain.Message) error
	FindByID(context.Context, string) (domain.Message, error)
	ListBox(context.Context, string, domain.Box) ([]domain.Message, error)
	HideCopy(context.Context, string, string) error
	Visible(context.Context, string, string) bool
}
type state struct {
	Messages map[string]domain.Message  `json:"messages"`
	Hidden   map[string]map[string]bool `json:"hidden"`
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
	s := &Store{path: path, data: state{map[string]domain.Message{}, map[string]map[string]bool{}}}
	b, e := os.ReadFile(path)
	if e == nil {
		if e = json.Unmarshal(b, &s.data); e != nil {
			return nil, e
		}
		if s.data.Messages == nil || s.data.Hidden == nil {
			return nil, fmt.Errorf("almacenamiento inválido")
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
func (s *Store) Save(_ context.Context, m domain.Message) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, ok := s.data.Messages[m.ID]; ok {
		return domain.ErrInvalid
	}
	s.data.Messages[m.ID] = m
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
	return m, nil
}
func (s *Store) Visible(_ context.Context, u, id string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	return !s.data.Hidden[u][id]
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
			m.Body = ""
			m.Attachments = nil
			out = append(out, m)
		}
	}
	sort.Slice(out, func(i, j int) bool { return out[i].CreatedAt.After(out[j].CreatedAt) })
	return out, nil
}
func (s *Store) HideCopy(_ context.Context, u, id string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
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
	if e := s.persist(); e != nil {
		return e
	}
	b, e := os.ReadFile(s.path)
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
	info, e := os.Stat(s.path + ".bak")
	if e == nil && time.Since(info.ModTime()) < maxAge {
		return nil
	}
	if e != nil && !os.IsNotExist(e) {
		return e
	}
	return s.Backup()
}
func (s *Store) Restore() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	b, e := os.ReadFile(s.path + ".bak")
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
	old := s.data
	s.data = restored
	if e = s.persist(); e != nil {
		s.data = old
		return e
	}
	return nil
}
