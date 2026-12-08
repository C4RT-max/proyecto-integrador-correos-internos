package mail

import (
	"context"
	"correos/internal/domain"
	"correos/internal/repository"
	"correos/internal/session"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"fmt"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

type Authorizer interface {
	CanRead(context.Context, session.Principal, domain.Message) error
	CanDelete(context.Context, session.Principal, domain.Message) error
}
type ParticipantAuthorizer struct{}

func (ParticipantAuthorizer) CanRead(_ context.Context, p session.Principal, m domain.Message) error {
	if p.UserID == m.SenderID {
		return nil
	}
	for _, u := range m.RecipientIDs {
		if u == p.UserID {
			return nil
		}
	}
	return domain.ErrDenied
}
func (a ParticipantAuthorizer) CanDelete(c context.Context, p session.Principal, m domain.Message) error {
	return a.CanRead(c, p, m)
}

type Directory interface {
	Exists(context.Context, string, string) error
}
type MailService struct {
	repo       repository.MailRepository
	authorizer Authorizer
	directory  Directory
	mu         sync.Mutex
	sent       map[string][]time.Time
	now        func() time.Time
}

func New(r repository.MailRepository, a Authorizer, d Directory) *MailService {
	return &MailService{repo: r, authorizer: a, directory: d, sent: map[string][]time.Time{}, now: time.Now}
}
func (s *MailService) Send(c context.Context, p session.Principal, token string, in domain.MessageInput) (domain.Message, error) {
	var m domain.Message
	in.Subject = strings.TrimSpace(in.Subject)
	if len(in.RecipientIDs) == 0 || len(in.RecipientIDs) > 50 || in.Subject == "" || len(in.Subject) > 200 || strings.TrimSpace(in.Body) == "" || len(in.Body) > 65536 {
		return m, fmt.Errorf("%w: destinatarios, asunto y cuerpo obligatorios; asunto máximo 200 bytes", domain.ErrInvalid)
	}
	seen := map[string]bool{}
	for i, u := range in.RecipientIDs {
		u = strings.TrimSpace(u)
		in.RecipientIDs[i] = u
		if u == "" || seen[u] {
			return m, fmt.Errorf("%w: destinatario vacío o repetido", domain.ErrInvalid)
		}
		seen[u] = true
		if e := s.directory.Exists(c, token, u); e != nil {
			if errors.Is(e, domain.ErrNotFound) {
				return m, fmt.Errorf("%w: destinatario inexistente", domain.ErrInvalid)
			}
			return m, e
		}
	}
	if len(in.Attachments) > 50 {
		return m, fmt.Errorf("%w: máximo 50 adjuntos", domain.ErrInvalid)
	}
	total := 0
	for _, a := range in.Attachments {
		if strings.TrimSpace(a.Name) == "" || len(a.Name) > 255 || strings.ContainsAny(a.Name, "\x00\r\n") || filepath.Base(a.Name) != a.Name || strings.ContainsAny(a.Name, "/\\") || a.Name == "." || a.Name == ".." {
			return m, fmt.Errorf("%w: nombre de adjunto", domain.ErrInvalid)
		}
		total += len(a.Data)
		if total > 10000000 {
			return m, fmt.Errorf("%w: adjuntos superan 10 MB", domain.ErrInvalid)
		}
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	now := s.now()
	recent := []time.Time{}
	for _, t := range s.sent[p.UserID] {
		if now.Sub(t) < time.Minute {
			recent = append(recent, t)
		}
	}
	if len(recent) >= 20 {
		return m, domain.ErrRate
	}
	id := make([]byte, 16)
	if _, e := rand.Read(id); e != nil {
		return m, e
	}
	m = domain.Message{ID: hex.EncodeToString(id), SenderID: p.UserID, RecipientIDs: in.RecipientIDs, Subject: in.Subject, Body: in.Body, Attachments: in.Attachments, CreatedAt: now.UTC()}
	if e := c.Err(); e != nil {
		return domain.Message{}, e
	}
	if e := s.repo.Save(c, m); e != nil {
		return domain.Message{}, e
	}
	s.sent[p.UserID] = append(recent, now)
	return m, nil
}
func (s *MailService) List(c context.Context, p session.Principal, b domain.Box) ([]domain.Message, error) {
	if b != domain.Inbox && b != domain.Sent {
		return nil, domain.ErrInvalid
	}
	return s.repo.ListBox(c, p.UserID, b)
}
func (s *MailService) authorizedMessage(c context.Context, p session.Principal, id string) (domain.Message, error) {
	m, e := s.repo.FindByID(c, id)
	if e != nil {
		return m, e
	}
	if e = s.authorizer.CanRead(c, p, m); e != nil {
		return domain.Message{}, e
	}
	if !s.repo.Visible(c, p.UserID, id) {
		return domain.Message{}, domain.ErrNotFound
	}
	return m, nil
}
func (s *MailService) Read(c context.Context, p session.Principal, id string) (domain.Message, error) {
	m, e := s.authorizedMessage(c, p, id)
	if e != nil {
		return domain.Message{}, e
	}
	m.Read, e = s.repo.MarkRead(c, p.UserID, id)
	if e != nil {
		return domain.Message{}, e
	}
	return m, nil
}
func (s *MailService) Delete(c context.Context, p session.Principal, id string) error {
	m, e := s.authorizedMessage(c, p, id)
	if e != nil {
		return e
	}
	if e = s.authorizer.CanDelete(c, p, m); e != nil {
		return e
	}
	return s.repo.HideCopy(c, p.UserID, id)
}
func (s *MailService) Download(c context.Context, p session.Principal, id string, n int) (domain.Attachment, error) {
	m, e := s.authorizedMessage(c, p, id)
	if e != nil {
		return domain.Attachment{}, e
	}
	if n < 0 || n >= len(m.Attachments) {
		return domain.Attachment{}, domain.ErrNotFound
	}
	return m.Attachments[n], nil
}
