package authclient

import (
	"bytes"
	"context"
	"correos/internal/config"
	"correos/internal/domain"
	"correos/internal/session"
	"encoding/json"
	"net/http"
	"strings"
)

type AuthClient struct {
	baseURL    string
	httpClient *http.Client
}
type LoginInput struct {
	UserID   string `json:"user_id"`
	Password string `json:"password"`
}

func New(url string, h *http.Client) (*AuthClient, error) {
	if e := config.CheckURL(url); e != nil {
		return nil, e
	}
	return &AuthClient{strings.TrimRight(url, "/"), h}, nil
}
func (a *AuthClient) call(ctx context.Context, path, token string, in, out any) error {
	var b bytes.Buffer
	if in != nil {
		if e := json.NewEncoder(&b).Encode(in); e != nil {
			return e
		}
	}
	r, e := http.NewRequestWithContext(ctx, "POST", a.baseURL+path, &b)
	if e != nil {
		return e
	}
	r.Header.Set("Content-Type", "application/json")
	if token != "" {
		r.Header.Set("Authorization", "Bearer "+token)
	}
	resp, e := a.httpClient.Do(r)
	if e != nil {
		return domain.ErrUnavailable
	}
	defer resp.Body.Close()
	switch resp.StatusCode {
	case 200:
		if out == nil {
			return nil
		}
		if e = json.NewDecoder(resp.Body).Decode(out); e != nil {
			return domain.ErrUnavailable
		}
		return nil
	case 401, 403:
		return domain.ErrSession
	case 429:
		if path == "/auth/login" {
			return domain.ErrLoginBlocked
		}
		return domain.ErrUnavailable
	case 404:
		return domain.ErrNotFound
	default:
		return domain.ErrUnavailable
	}
}
func (a *AuthClient) Login(ctx context.Context, in LoginInput) (string, error) {
	var out struct {
		Token string `json:"token"`
	}
	e := a.call(ctx, "/auth/login", "", in, &out)
	if e == nil && out.Token == "" {
		e = domain.ErrUnavailable
	}
	return out.Token, e
}
func (a *AuthClient) Validate(ctx context.Context, token string) (session.Principal, error) {
	var p session.Principal
	if token == "" {
		return p, domain.ErrSession
	}
	e := a.call(ctx, "/auth/validate", token, nil, &p)
	if e == nil && (p.UserID == "" || p.Role == "") {
		e = domain.ErrUnavailable
	}
	return p, e
}
func (a *AuthClient) Exists(ctx context.Context, token, id string) error {
	return a.call(ctx, "/auth/exists", token, map[string]string{"user_id": id}, nil)
}
func (a *AuthClient) Logout(ctx context.Context, token string) error {
	return a.call(ctx, "/auth/logout", token, nil, nil)
}
