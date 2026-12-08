package handler

import (
	"correos/internal/domain"
	"correos/internal/mail"
	"correos/internal/session"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"strconv"
	"strings"
)

type BackupStore interface {
	Backup() error
	Restore() error
}

type Handler struct {
	backup   BackupStore
	mail     *mail.MailService
	sessions session.SessionValidator
}

func New(m *mail.MailService, s session.SessionValidator, b BackupStore) *Handler {
	return &Handler{mail: m, sessions: s, backup: b}
}
func reply(w http.ResponseWriter, status int, v any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	if e := json.NewEncoder(w).Encode(v); e != nil {
		return
	}
}
func fail(w http.ResponseWriter, e error) {
	code := 500
	msg := "error interno"
	switch {
	case errors.Is(e, domain.ErrInvalid):
		code = 400
		msg = e.Error()
	case errors.Is(e, domain.ErrDenied):
		code = 403
		msg = e.Error()
	case errors.Is(e, domain.ErrNotFound):
		code = 404
		msg = e.Error()
	case errors.Is(e, domain.ErrRate):
		code = 429
		msg = e.Error()
	case errors.Is(e, domain.ErrSession):
		code = 401
		msg = e.Error()
	case errors.Is(e, domain.ErrUnavailable):
		code = 503
		msg = "FastAPI no disponible; intente más tarde"
	}
	reply(w, code, map[string]string{"error": msg})
}
func (h *Handler) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path == "/health" && r.Method == "GET" {
		reply(w, 200, map[string]string{"status": "ok"})
		return
	}
	scheme, token, ok := strings.Cut(r.Header.Get("Authorization"), " ")
	if !ok || !strings.EqualFold(scheme, "Bearer") || token == "" || strings.ContainsAny(token, " \t\r\n") {
		fail(w, domain.ErrSession)
		return
	}
	p, e := h.sessions.Validate(r.Context(), token)
	if e != nil {
		fail(w, e)
		return
	}
	c := r.Context()
	path := strings.Trim(r.URL.Path, "/")
	switch {
	case strings.HasPrefix(path, "admin/") && p.Role != "admin":
		fail(w, domain.ErrDenied)
	case r.Method == "POST" && (path == "admin/backup" || path == "admin/restore"):
		if h.backup == nil {
			fail(w, domain.ErrUnavailable)
			return
		}
		var e error
		if path == "admin/backup" {
			e = h.backup.Backup()
		} else {
			e = h.backup.Restore()
		}
		if e != nil {
			fail(w, e)
			return
		}
		reply(w, 200, map[string]string{"status": "ok"})
	case r.Method == "GET" && (path == "inbox" || path == "sent"):
		v, e := h.mail.List(c, p, domain.Box(path))
		if e != nil {
			fail(w, e)
			return
		}
		reply(w, 200, v)
	case r.Method == "POST" && path == "messages":
		var in domain.MessageInput
		d := json.NewDecoder(http.MaxBytesReader(w, r.Body, 15<<20))
		d.DisallowUnknownFields()
		if e := d.Decode(&in); e != nil {
			fail(w, domain.ErrInvalid)
			return
		}
		if e := d.Decode(new(any)); e != io.EOF {
			fail(w, domain.ErrInvalid)
			return
		}
		v, e := h.mail.Send(c, p, token, in)
		if e != nil {
			fail(w, e)
			return
		}
		reply(w, 201, map[string]string{"id": v.ID})
	case strings.HasPrefix(path, "messages/"):
		parts := strings.Split(path, "/")
		id := parts[1]
		if len(parts) == 2 && r.Method == "GET" {
			v, e := h.mail.Read(c, p, id)
			if e != nil {
				fail(w, e)
				return
			}
			v.Attachments = append([]domain.Attachment(nil), v.Attachments...)
			for i := range v.Attachments {
				v.Attachments[i].Data = nil
			}
			reply(w, 200, v)
			return
		}
		if len(parts) == 2 && r.Method == "DELETE" {
			if e := h.mail.Delete(c, p, id); e != nil {
				fail(w, e)
				return
			}
			reply(w, 200, map[string]string{"status": "eliminado"})
			return
		}
		if len(parts) == 4 && parts[2] == "attachments" && r.Method == "GET" {
			n, e := strconv.Atoi(parts[3])
			if e != nil {
				fail(w, domain.ErrInvalid)
				return
			}
			v, e := h.mail.Download(c, p, id, n)
			if e != nil {
				fail(w, e)
				return
			}
			reply(w, 200, v)
			return
		}
		fail(w, domain.ErrNotFound)
	default:
		fail(w, domain.ErrNotFound)
	}
}
