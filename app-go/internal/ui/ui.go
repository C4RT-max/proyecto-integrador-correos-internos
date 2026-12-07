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
)

type ConsoleUI struct {
	input *bufio.Scanner
	out   io.Writer
}
type App struct {
	ui  ConsoleUI
	api *client.APIClient
}

func New(a *client.APIClient, in io.Reader, out io.Writer) *App {
	return &App{ConsoleUI{bufio.NewScanner(in), out}, a}
}
func (u ConsoleUI) ask(p string) (string, error) {
	fmt.Fprint(u.out, p+": ")
	if !u.input.Scan() {
		return "", io.EOF
	}
	return strings.TrimSpace(u.input.Text()), nil
}
func (u ConsoleUI) password() (string, error) {
	info, e := os.Stdin.Stat()
	if e != nil || info.Mode()&os.ModeCharDevice == 0 {
		return u.ask("Contraseña (entrada no interactiva)")
	}
	off := exec.Command("stty", "-echo")
	off.Stdin = os.Stdin
	if e = off.Run(); e != nil {
		return "", fmt.Errorf("no se pudo ocultar la contraseña")
	}
	defer func() {
		on := exec.Command("stty", "echo")
		on.Stdin = os.Stdin
		if e := on.Run(); e != nil {
			fmt.Fprintln(u.out, "No se pudo restaurar eco; ejecute stty echo")
		}
		fmt.Fprintln(u.out)
	}()
	return u.ask("Contraseña")
}
func (a *App) Run(c context.Context) error {
	u := a.ui
	fmt.Fprintln(u.out, "CORREOS INTERNOS | Grupo 9")
	for {
		if !a.api.Active() {
			id, e := u.ask("Usuario (0 para salir)")
			if e != nil || id == "0" {
				return nil
			}
			pw, e := u.password()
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
		if e != nil {
			return nil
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
			fmt.Fprintf(u.out, "%s | %s -> %s | %s\n", x.ID, x.SenderID, strings.Join(x.RecipientIDs, ","), x.Subject)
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
			f, e := os.OpenFile(filepath.Base(v.Name), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
			if e != nil {
				return e
			}
			_, we := f.Write(v.Data)
			ce := f.Close()
			if we != nil {
				return we
			}
			if ce != nil {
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
