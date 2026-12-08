package config

import (
	"crypto/tls"
	"crypto/x509"
	"fmt"
	"net/http"
	"net/url"
	"os"
	"time"
)

type Config struct{ Listen, ServerURL, AuthURL, DataPath, Cert, Key, CA string }

func Load() Config {
	return Config{os.Getenv("MAIL_LISTEN"), os.Getenv("MAIL_URL"), os.Getenv("AUTH_URL"), os.Getenv("MAIL_DATA"), os.Getenv("TLS_CERT"), os.Getenv("TLS_KEY"), os.Getenv("TLS_CA")}
}
func HTTPClient(ca string) (*http.Client, error) {
	roots, err := x509.SystemCertPool()
	if err != nil || roots == nil {
		roots = x509.NewCertPool()
	}
	if ca != "" {
		b, e := os.ReadFile(ca)
		if e != nil {
			return nil, e
		}
		if !roots.AppendCertsFromPEM(b) {
			return nil, fmt.Errorf("CA inválida")
		}
	}
	return &http.Client{Timeout: 10 * time.Second, Transport: &http.Transport{TLSClientConfig: &tls.Config{RootCAs: roots, MinVersion: tls.VersionTLS12}}, CheckRedirect: func(_ *http.Request, _ []*http.Request) error { return http.ErrUseLastResponse }}, nil
}
func CheckURL(s string) error {
	u, e := url.Parse(s)
	if e != nil || u.Scheme != "https" || u.Hostname() == "" || u.User != nil || u.RawQuery != "" || u.Fragment != "" || u.ForceQuery || (u.Path != "" && u.Path != "/") {
		return fmt.Errorf("se requiere URL HTTPS válida")
	}
	return nil
}
