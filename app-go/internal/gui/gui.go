// Package gui presenta la aplicación de correo en un navegador local.
package gui

import (
	"context"
	"correos/internal/authclient"
	"correos/internal/domain"
	"crypto/rand"
	"crypto/subtle"
	"embed"
	"encoding/hex"
	"errors"
	"fmt"
	"html/template"
	"io"
	"log"
	"mime"
	"net"
	"net/http"
	"strconv"
	"strings"
	"sync"
)

//go:embed pages.html style.css
var files embed.FS

type MailClient interface {
	Login(context.Context, authclient.LoginInput) error
	Logout(context.Context) error
	Active() bool
	ListInbox(context.Context) ([]domain.Message, error)
	ListSent(context.Context) ([]domain.Message, error)
	Send(context.Context, domain.MessageInput) (string, error)
	Read(context.Context, string) (domain.Message, error)
	Delete(context.Context, string) error
	Download(context.Context, string, int) (domain.Attachment, error)
}

type App struct {
	mu                               sync.Mutex // APIClient conserva el token en memoria y no es concurrente.
	api                              MailClient
	host, csrf, user, notice, server string
	tpl                              *template.Template
}

type page struct {
	Title, View, CSRF, User, Error, Notice, Server string
	Rows                                           []domain.Message
	Message                                        domain.Message
	Recipient, Subject, Body                       string
}

func New(api MailClient, host, server string) (*App, error) {
	name, _, e := net.SplitHostPort(host)
	if e != nil || net.ParseIP(name) == nil || !net.ParseIP(name).IsLoopback() {
		return nil, fmt.Errorf("GUI_LISTEN debe ser una dirección IP loopback con puerto")
	}
	secret := make([]byte, 32)
	if _, e := rand.Read(secret); e != nil {
		return nil, e
	}
	t, e := template.ParseFS(files, "pages.html")
	if e != nil {
		return nil, e
	}
	return &App{api: api, host: host, csrf: hex.EncodeToString(secret), tpl: t, server: server}, nil
}

func (a *App) Close(ctx context.Context) error {
	a.mu.Lock()
	defer a.mu.Unlock()
	return a.api.Logout(ctx)
}

func (a *App) render(w http.ResponseWriter, p page) {
	p.CSRF, p.User, p.Server = a.csrf, a.user, a.server
	if p.View == "login" {
		p.User = ""
	}
	w.Header().Set("Content-Type", "text/html; charset=utf-8")
	if e := a.tpl.Execute(w, p); e != nil {
		log.Printf("No se pudo presentar la página: %v", e)
	}
}
func (a *App) failure(w http.ResponseWriter, p page, e error) {
	msg := e.Error()
	p.Rows = nil
	p.Message = domain.Message{}
	switch {
	case errors.Is(e, domain.ErrLoginBlocked):
		p.Error = "Cuenta bloqueada temporalmente. Espere antes de reintentar."
	case p.View == "login" && errors.Is(e, domain.ErrSession):
		p.Error = "Usuario o contraseña incorrectos. Revise los datos e inténtelo otra vez."
	case errors.Is(e, domain.ErrSession) || strings.HasPrefix(msg, "HTTP 401") || !a.api.Active() && p.View != "login":
		a.user = ""
		p = page{Title: "Iniciar sesión", View: "login", Error: "Sesión vencida o revocada. Inicie sesión nuevamente."}
	case errors.Is(e, domain.ErrUnavailable) || strings.HasPrefix(msg, "HTTP 503"):
		p.Error = "FastAPI no disponible. Intente nuevamente cuando se restablezca el servicio."
	case strings.HasPrefix(msg, "servidor no disponible"):
		p.Error = "Servidor de correo sin respuesta. Revise la conexión e inténtelo nuevamente."
	case strings.HasPrefix(msg, "HTTP 400") || errors.Is(e, domain.ErrInvalid):
		p.Error = "Dato inválido: revise los campos, destinatarios y adjuntos. " + strings.TrimPrefix(msg, "HTTP 400: ")
	case strings.HasPrefix(msg, "HTTP 403"):
		p.Error = "Acceso denegado. Seleccione un mensaje de su propio buzón."
	case strings.HasPrefix(msg, "HTTP 404"):
		p.Error = "Mensaje no disponible. Actualice la bandeja."
	case strings.HasPrefix(msg, "HTTP 429"):
		p.Error = "Límite de operaciones alcanzado. Espere un minuto e inténtelo nuevamente."
	default:
		p.Error = "No se pudo completar la operación. Intente nuevamente."
	}
	a.render(w, p)
}
func (a *App) redirect(w http.ResponseWriter, r *http.Request, path, notice string) {
	a.notice = notice
	http.Redirect(w, r, path, http.StatusSeeOther)
}
func (a *App) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("X-Content-Type-Options", "nosniff")
	w.Header().Set("X-Frame-Options", "DENY")
	w.Header().Set("Content-Security-Policy", "default-src 'none'; style-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
	// Same-origin preserves Origin on browser form POSTs while hiding cross-origin referrers.
	w.Header().Set("Referrer-Policy", "same-origin")
	if r.Host != a.host {
		http.Error(w, "Dirección local no autorizada", http.StatusForbidden)
		return
	}
	if r.URL.Path == "/style.css" && r.Method == "GET" {
		b, e := files.ReadFile("style.css")
		if e != nil {
			http.Error(w, "Estilo no disponible", 500)
			return
		}
		w.Header().Set("Content-Type", "text/css; charset=utf-8")
		if _, e = w.Write(b); e != nil {
			log.Print(e)
		}
		return
	}
	if r.Method != "GET" && r.Method != "POST" {
		http.Error(w, "Método no permitido", 405)
		return
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	if r.Method == "POST" {
		scheme := "http"
		if r.TLS != nil {
			scheme = "https"
		}
		if o := r.Header.Get("Origin"); o != "" && o != scheme+"://"+a.host {
			http.Error(w, "Origen no autorizado", 403)
			return
		}
		r.Body = http.MaxBytesReader(w, r.Body, 12<<20)
		var e error
		if strings.HasPrefix(r.Header.Get("Content-Type"), "multipart/form-data") {
			e = r.ParseMultipartForm(11 << 20)
			if r.MultipartForm != nil {
				defer func() {
					if e := r.MultipartForm.RemoveAll(); e != nil {
						log.Print(e)
					}
				}()
			}
		} else {
			e = r.ParseForm()
		}
		if e != nil {
			a.render(w, page{Title: "Solicitud inválida", View: "error", Error: "Dato inválido o archivo demasiado grande. Regrese e inténtelo nuevamente."})
			return
		}
		if subtle.ConstantTimeCompare([]byte(r.PostForm.Get("csrf")), []byte(a.csrf)) != 1 {
			http.Error(w, "Formulario no autorizado. Recargue la página.", 403)
			return
		}
	}
	c := r.Context()
	p := page{Notice: a.notice}
	a.notice = ""
	if r.URL.Path == "/" {
		if a.api.Active() {
			http.Redirect(w, r, "/inbox", 303)
		} else {
			http.Redirect(w, r, "/login", 303)
		}
		return
	}
	if r.URL.Path == "/login" {
		if a.api.Active() {
			http.Redirect(w, r, "/inbox", 303)
			return
		}
		p.Title, p.View = "Iniciar sesión", "login"
		if r.Method == "POST" {
			id := strings.TrimSpace(r.PostForm.Get("user"))
			pw := r.PostForm.Get("password")
			if id == "" || pw == "" {
				p.Error = "Dato inválido. Complete usuario y contraseña."
				a.render(w, p)
				return
			}
			e := a.api.Login(c, authclient.LoginInput{UserID: id, Password: pw})
			r.PostForm.Del("password")
			r.Form.Del("password")
			if e != nil {
				a.failure(w, p, e)
				return
			}
			a.user = id
			a.redirect(w, r, "/inbox", "Sesión iniciada correctamente.")
			return
		}
		a.render(w, p)
		return
	}
	if !a.api.Active() {
		a.user = ""
		a.render(w, page{Title: "Iniciar sesión", View: "login", Error: "Inicie sesión para continuar."})
		return
	}
	switch r.URL.Path {
	case "/logout":
		if r.Method != "POST" {
			http.Error(w, "Método no permitido", 405)
			return
		}
		e := a.api.Logout(c)
		a.user = ""
		notice := "Sesión cerrada correctamente."
		if e != nil {
			notice = "Sesión local cerrada. FastAPI no confirmó la revocación."
		}
		a.redirect(w, r, "/login", notice)
	case "/inbox", "/sent", "/read", "/delete":
		p.View = strings.TrimPrefix(r.URL.Path, "/")
		p.Title = map[string]string{"inbox": "Bandeja de entrada", "sent": "Enviados", "read": "Leer mensaje", "delete": "Eliminar mensaje"}[p.View]
		if r.Method == "POST" {
			id := r.PostForm.Get("id")
			if id == "" {
				p.Error = "Dato inválido. Seleccione un mensaje."
				a.render(w, p)
				return
			}
			if p.View == "read" {
				m, e := a.api.Read(c, id)
				if e != nil {
					a.failure(w, p, e)
					return
				}
				p.Message = m
				p.Notice = "Mensaje abierto correctamente."
				a.render(w, p)
				return
			}
			if p.View == "delete" {
				if e := a.api.Delete(c, id); e != nil {
					a.failure(w, p, e)
					return
				}
				a.redirect(w, r, "/delete", "Copia eliminada correctamente.")
				return
			}
			http.Error(w, "Método no permitido", 405)
			return
		}
		var e error
		if p.View == "sent" {
			p.Rows, e = a.api.ListSent(c)
		} else {
			p.Rows, e = a.api.ListInbox(c)
		}
		if e == nil && (p.View == "read" || p.View == "delete") {
			var sent []domain.Message
			sent, e = a.api.ListSent(c)
			if e == nil {
				seen := map[string]bool{}
				for _, m := range p.Rows {
					seen[m.ID] = true
				}
				for _, m := range sent {
					if !seen[m.ID] {
						p.Rows = append(p.Rows, m)
					}
				}
			}
		}
		if e != nil {
			a.failure(w, p, e)
			return
		}
		a.render(w, p)
	case "/send":
		p.View, p.Title = "send", "Enviar mensaje"
		if r.Method == "POST" {
			p.Recipient, p.Subject, p.Body = r.PostForm.Get("recipient"), r.PostForm.Get("subject"), r.PostForm.Get("body")
			in := domain.MessageInput{RecipientIDs: strings.Split(p.Recipient, ","), Subject: p.Subject, Body: p.Body}
			if r.MultipartForm != nil {
				total := 0
				for _, fh := range r.MultipartForm.File["attachment"] {
					f, e := fh.Open()
					if e != nil {
						a.failure(w, p, e)
						return
					}
					b, e := io.ReadAll(io.LimitReader(f, 10000001))
					ce := f.Close()
					if e != nil || ce != nil {
						a.failure(w, p, domain.ErrInvalid)
						return
					}
					total += len(b)
					if total > 10000000 {
						a.failure(w, p, domain.ErrInvalid)
						return
					}
					in.Attachments = append(in.Attachments, domain.Attachment{Name: fh.Filename, MediaType: "application/octet-stream", Data: b})
				}
			}
			if _, e := a.api.Send(c, in); e != nil {
				a.failure(w, p, e)
				return
			}
			a.redirect(w, r, "/send", "Mensaje enviado correctamente.")
			return
		}
		a.render(w, p)
	case "/download":
		if r.Method != "POST" {
			http.Error(w, "Método no permitido", 405)
			return
		}
		p.Title, p.View = "Leer mensaje", "read"
		n, e := strconv.Atoi(r.PostForm.Get("index"))
		if e != nil {
			a.failure(w, p, domain.ErrInvalid)
			return
		}
		att, e := a.api.Download(c, r.PostForm.Get("id"), n)
		if e != nil {
			a.failure(w, p, e)
			return
		}
		w.Header().Set("Content-Type", "application/octet-stream")
		w.Header().Set("Content-Disposition", mime.FormatMediaType("attachment", map[string]string{"filename": att.Name}))
		if _, e = w.Write(att.Data); e != nil {
			log.Print(e)
		}
	default:
		http.NotFound(w, r)
	}
}
