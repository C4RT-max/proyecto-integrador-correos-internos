package session

import "context"

type Principal struct {
	UserID string `json:"user_id"`
	Role   string `json:"role"`
}
type SessionValidator interface {
	Validate(context.Context, string) (Principal, error)
}
