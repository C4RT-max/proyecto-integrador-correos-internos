package domain

import (
	"errors"
	"time"
)

var (
	ErrInvalid     = errors.New("datos inválidos")
	ErrDenied      = errors.New("acceso denegado")
	ErrNotFound    = errors.New("mensaje no encontrado")
	ErrRate        = errors.New("límite de 20 envíos por minuto")
	ErrUnavailable = errors.New("autenticación no disponible")
	ErrSession     = errors.New("sesión inválida o vencida")
)

type Box string

const (
	Inbox Box = "inbox"
	Sent  Box = "sent"
)

type Attachment struct {
	Name      string `json:"name"`
	MediaType string `json:"media_type"`
	Data      []byte `json:"data"`
}
type Message struct {
	ID           string       `json:"id"`
	SenderID     string       `json:"sender"`
	RecipientIDs []string     `json:"recipients"`
	Subject      string       `json:"subject"`
	Body         string       `json:"body"`
	Attachments  []Attachment `json:"attachments,omitempty"`
	CreatedAt    time.Time    `json:"created_at"`
}
type MessageInput struct {
	RecipientIDs []string     `json:"recipients"`
	Subject      string       `json:"subject"`
	Body         string       `json:"body"`
	Attachments  []Attachment `json:"attachments,omitempty"`
}
