package ui

import (
	"bufio"
	"context"
	"correos/internal/authclient"
	"correos/internal/client"
	"correos/internal/domain"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"time"
)

type ConsoleUI struct {
	input    *bufio.Scanner
	out      io.Writer
	terminal *os.File
}
type App struct {
	ui  ConsoleUI
	api *client.APIClient
}

func New(a *client.APIClient, in io.Reader, out io.Writer) *App {
	s := bufio.NewScanner(in)
	s.Buffer(make([]byte, 4096), 256*1024)
	var terminal *os.File
	if f, ok := in.(*os.File); ok {
		if info, e := f.Stat(); e == nil && info.Mode()&os.ModeCharDevice != 0 {
			terminal = f
		}
	}
	return &App{ConsoleUI{s, out, terminal}, a}
}
func (u ConsoleUI) ask(p string) (string, error) {
	return u.read(p, true)
}
func (u ConsoleUI) read(p string, trim bool) (string, error) {
	fmt.Fprint(u.out, p+": ")
	if !u.input.Scan() {
		if e := u.input.Err(); e != nil {
			return "", e
		}
		return "", io.EOF
	}
	if trim {
		return strings.TrimSpace(u.input.Text()), nil
	}
	return u.input.Text(), nil
}
func (u ConsoleUI) password() (string, error) {
	if u.terminal == nil {
		return u.read("Contraseña (entrada no interactiva)", false)
	}
	get := exec.Command("stty", "-g")
	get.Stdin = u.terminal
	state, e := get.Output()
	if e != nil {
		return "", fmt.Errorf("no se pudo consultar terminal; use Bash/WSL: %w", e)
	}
	off := exec.Command("stty", "-echo")
	off.Stdin = u.terminal
	if e = off.Run(); e != nil {
		return "", fmt.Errorf("no se pudo ocultar la contraseña")
	}
	defer func() {
		on := exec.Command("stty", strings.TrimSpace(string(state)))
		on.Stdin = u.terminal
		if e := on.Run(); e != nil {
			fmt.Fprintln(u.out, "No se pudo restaurar eco; ejecute stty echo")
		}
		fmt.Fprintln(u.out)
	}()
	return u.read("Contraseña", false)
}
func (a *App) Run(c context.Context) error {
	u := a.ui
	defer func() {
		if a.api.Active() {
			ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
			defer cancel()
			if e := a.api.Logout(ctx); e != nil {
				fmt.Fprintln(u.out, "Aviso al cerrar sesión:", e)
			}
		}
	}()
	fmt.Fprintln(u.out, "CORREOS INTERNOS | Grupo 9")
	for {
		if !a.api.Active() {
			id, e := u.ask("Usuario (0 para salir)")
			if e == io.EOF || id == "0" {
				return nil
			}
			if e != nil {
				return e
			}
			pw, e := u.password()
			if e == io.EOF {
				return nil
			}
			if e != nil {
				return e
			}
			e = a.api.Login(c, authclient.LoginInput{UserID: id, Password: pw})
			pw = ""
			if e != nil {
				fmt.Fprintln(u.out, "Error:", e)
				continue
			}
			fmt.Fprintln(u.out, "Sesión iniciada")
		}
		fmt.Fprintln(u.out, "1 Bandeja | 2 Enviados | 3 Leer | 4 Enviar | 5 Eliminar copia | 6 Descargar | 7 Cerrar sesión | 0 Salir")
		op, e := u.ask("Opción")
		if e == io.EOF {
			return nil
		}
		if e != nil {
			return e
		}
		if op == "0" {
			if e := a.api.Logout(c); e != nil {
				fmt.Fprintln(u.out, "Aviso:", e)
			}
			return nil
		}
		if e = a.operation(c, op); e != nil {
			if e == io.EOF {
				return nil
			}
			fmt.Fprintln(u.out, "Error:", e)
		}
	}
}
func (a *App) operation(c context.Context, op string) error {
	u := a.ui
	switch op {
	case "1", "2":
		var m []domain.Message
		var e error
		if op == "1" {
			m, e = a.api.ListInbox(c)
		} else {
			m, e = a.api.ListSent(c)
		}
		if e != nil {
			return e
		}
		if len(m) == 0 {
			fmt.Fprintln(u.out, "Sin mensajes")
		}
		for _, x := range m {
			status := ""
			if op == "1" {
				if x.Read {
					status = "[Leído] "
				} else {
					status = "[No leído] "
				}
			}
			fmt.Fprintf(u.out, "%s%s | %s -> %s | %s\n", status, x.ID, x.SenderID, strings.Join(x.RecipientIDs, ","), x.Subject)
		}
	case "3", "5", "6":
		id, e := u.ask("ID del mensaje")
		if e != nil {
			return e
		}
		if op == "3" {
			m, e := a.api.Read(c, id)
			if e != nil {
				return e
			}
			fmt.Fprintf(u.out, "De: %s\nAsunto: %s\n%s\n", m.SenderID, m.Subject, m.Body)
			for i, x := range m.Attachments {
				fmt.Fprintf(u.out, "Adjunto %d: %s\n", i, x.Name)
			}
		} else if op == "5" {
			if e = a.api.Delete(c, id); e != nil {
				return e
			}
			fmt.Fprintln(u.out, "Copia eliminada")
		} else {
			n, e := u.ask("Número de adjunto (desde 0)")
			if e != nil {
				return e
			}
			i, e := strconv.Atoi(n)
			if e != nil {
				return fmt.Errorf("número inválido")
			}
			v, e := a.api.Download(c, id, i)
			if e != nil {
				return e
			}
			if v.Name == "" || v.Name == "." || v.Name == ".." || filepath.Base(v.Name) != v.Name || strings.ContainsAny(v.Name, "/\\\x00\r\n") {
				return fmt.Errorf("nombre de adjunto inválido")
			}
			f, e := os.OpenFile(v.Name, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
			if e != nil {
				return e
			}
			_, we := f.Write(v.Data)
			ce := f.Close()
			if we != nil {
				os.Remove(v.Name)
				return we
			}
			if ce != nil {
				os.Remove(v.Name)
				return ce
			}
			fmt.Fprintln(u.out, "Descargado:", v.Name)
		}
	case "4":
		to, e := u.ask("Destinatarios separados por coma")
		if e != nil {
			return e
		}
		s, e := u.ask("Asunto")
		if e != nil {
			return e
		}
		b, e := u.ask("Mensaje")
		if e != nil {
			return e
		}
		path, e := u.ask("Ruta de adjunto (vacío si ninguno)")
		if e != nil {
			return e
		}
		in := domain.MessageInput{Subject: s, Body: b}
		for _, x := range strings.Split(to, ",") {
			in.RecipientIDs = append(in.RecipientIDs, strings.TrimSpace(x))
		}
		if path != "" {
			f, e := os.Open(path)
			if e != nil {
				return e
			}
			info, e := f.Stat()
			if e != nil || !info.Mode().IsRegular() {
				f.Close()
				return fmt.Errorf("el adjunto debe ser un archivo regular")
			}
			data, e := io.ReadAll(io.LimitReader(f, 10000001))
			ce := f.Close()
			if e != nil {
				return e
			}
			if ce != nil {
				return ce
			}
			if len(data) > 10000000 {
				return fmt.Errorf("adjunto supera 10 MB")
			}
			in.Attachments = []domain.Attachment{{Name: filepath.Base(path), MediaType: "application/octet-stream", Data: data}}
		}
		id, e := a.api.Send(c, in)
		if e != nil {
			return e
		}
		fmt.Fprintln(u.out, "Enviado:", id)
	case "7":
		if e := a.api.Logout(c); e != nil {
			return e
		}
		fmt.Fprintln(u.out, "Sesión cerrada")
	default:
		return fmt.Errorf("opción inválida")
	}
	return nil
}
