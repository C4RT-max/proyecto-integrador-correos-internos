package client

import (
	"bytes"
	"context"
	"correos/internal/authclient"
	"correos/internal/config"
	"correos/internal/domain"
	"encoding/json"
	"fmt"
	"net/http"
	"net/url"
	"strings"
)

type APIClient struct {
	baseURL    string
	httpClient *http.Client
	token      string
	auth       *authclient.AuthClient
}

func New(url string, h *http.Client, a *authclient.AuthClient) (*APIClient, error) {
	if e := config.CheckURL(url); e != nil {
		return nil, e
	}
	return &APIClient{baseURL: strings.TrimRight(url, "/"), httpClient: h, auth: a}, nil
}
func (a *APIClient) Login(c context.Context, in authclient.LoginInput) error {
	if a.Active() {
		if e := a.Logout(c); e != nil {
			return e
		}
	}
	t, e := a.auth.Login(c, in)
	if e == nil {
		a.token = t
	}
	return e
}
func (a *APIClient) Active() bool { return a.token != "" }
func (a *APIClient) Logout(c context.Context) error {
	t := a.token
	a.token = ""
	if t == "" {
		return nil
	}
	return a.auth.Logout(c, t)
}
func (a *APIClient) do(c context.Context, method, path string, in, out any) error {
	if !a.Active() {
		return domain.ErrSession
	}
	var b bytes.Buffer
	if in != nil {
		if e := json.NewEncoder(&b).Encode(in); e != nil {
			return e
		}
	}
	r, e := http.NewRequestWithContext(c, method, a.baseURL+path, &b)
	if e != nil {
		return e
	}
	r.Header.Set("Authorization", "Bearer "+a.token)
	r.Header.Set("Content-Type", "application/json")
	resp, e := a.httpClient.Do(r)
	if e != nil {
		return fmt.Errorf("servidor no disponible: %w", e)
	}
	defer resp.Body.Close()
	if resp.StatusCode == 401 {
		a.token = ""
	}
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		var v map[string]string
		if e = json.NewDecoder(resp.Body).Decode(&v); e != nil {
			return fmt.Errorf("HTTP %d", resp.StatusCode)
		}
		return fmt.Errorf("HTTP %d: %s", resp.StatusCode, v["error"])
	}
	if out != nil {
		return json.NewDecoder(resp.Body).Decode(out)
	}
	return nil
}
func (a *APIClient) ListInbox(c context.Context) ([]domain.Message, error) {
	var v []domain.Message
	e := a.do(c, "GET", "/inbox", nil, &v)
	return v, e
}
func (a *APIClient) ListSent(c context.Context) ([]domain.Message, error) {
	var v []domain.Message
	e := a.do(c, "GET", "/sent", nil, &v)
	return v, e
}
func (a *APIClient) Send(c context.Context, in domain.MessageInput) (string, error) {
	var v map[string]string
	e := a.do(c, "POST", "/messages", in, &v)
	return v["id"], e
}
func (a *APIClient) Read(c context.Context, id string) (domain.Message, error) {
	var v domain.Message
	e := a.do(c, "GET", "/messages/"+url.PathEscape(id), nil, &v)
	return v, e
}
func (a *APIClient) Delete(c context.Context, id string) error {
	return a.do(c, "DELETE", "/messages/"+url.PathEscape(id), nil, nil)
}
func (a *APIClient) Download(c context.Context, id string, n int) (domain.Attachment, error) {
	var v domain.Attachment
	e := a.do(c, "GET", fmt.Sprintf("/messages/%s/attachments/%d", url.PathEscape(id), n), nil, &v)
	return v, e
}
