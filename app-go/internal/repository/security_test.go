package repository

import (
	"bytes"
	"context"
	"correos/internal/domain"
	"os"
	"path/filepath"
	"testing"
)

func TestSecurityBackupWrongKeyAndTamper(t *testing.T) {
	p := filepath.Join(t.TempDir(), "mail.json")
	r, e := New(p)
	if e != nil {
		t.Fatal(e)
	}
	if e = r.Save(context.Background(), domain.Message{ID: "one", Body: "secret-test-content"}); e != nil {
		t.Fatal(e)
	}
	if e = r.Backup(); e != nil {
		t.Fatal(e)
	}
	b, _ := os.ReadFile(p + ".bak")
	if bytes.Contains(b, []byte("secret-test-content")) {
		t.Fatal("plaintext in backup")
	}
	original, _ := os.ReadFile(p)
	kp := filepath.Join(filepath.Dir(p), ".keys", "mail.json.key")
	key, _ := os.ReadFile(kp)
	if e = os.WriteFile(kp, make([]byte, 32), 0600); e != nil {
		t.Fatal(e)
	}
	if e = r.Restore(); e == nil {
		t.Fatal("accepted wrong key")
	}
	after, _ := os.ReadFile(p)
	if !bytes.Equal(original, after) {
		t.Fatal("changed live data on failure")
	}
	os.WriteFile(kp, key, 0600)
	b[len(b)-1] ^= 1
	os.WriteFile(p+".bak", b, 0600)
	if e = r.Restore(); e == nil {
		t.Fatal("accepted altered backup")
	}
	after, _ = os.ReadFile(p)
	if !bytes.Equal(original, after) {
		t.Fatal("changed live data on tamper")
	}
	t.Log("AES-GCM rejects wrong key and altered ciphertext without replacing live data")
}
