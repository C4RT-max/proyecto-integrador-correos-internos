package repository

import (
	"bytes"
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

var backupMagic = []byte("G9BK1")

func backupKey(path string) ([]byte, error) {
	base := strings.TrimSuffix(path, ".bak")
	keypath := os.Getenv("MAIL_BACKUP_KEY")
	if keypath == "" {
		keypath = filepath.Join(filepath.Dir(base), ".keys", filepath.Base(base)+".key")
	}
	b, e := os.ReadFile(keypath)
	if e == nil {
		info, err := os.Stat(keypath)
		if err != nil {
			return nil, err
		}
		if len(b) != 32 || info.Mode().Perm()&0077 != 0 {
			return nil, fmt.Errorf("clave de respaldo inválida o permisos excesivos")
		}
		return b, nil
	}
	if !os.IsNotExist(e) {
		return nil, e
	}
	if old, err := os.ReadFile(base + ".bak"); err == nil && bytes.HasPrefix(old, backupMagic) {
		return nil, fmt.Errorf("falta clave del respaldo existente")
	}
	if e = os.MkdirAll(filepath.Dir(keypath), 0700); e != nil {
		return nil, e
	}
	b = make([]byte, 32)
	if _, e = rand.Read(b); e != nil {
		return nil, e
	}
	f, e := os.OpenFile(keypath, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
	if os.IsExist(e) {
		return backupKey(path)
	}
	if e != nil {
		return nil, e
	}
	_, e = f.Write(b)
	if e == nil {
		e = f.Sync()
	}
	ce := f.Close()
	if e == nil {
		e = ce
	}
	return b, e
}
func sealBackup(path string, plain []byte) ([]byte, error) {
	key, e := backupKey(path)
	if e != nil {
		return nil, e
	}
	block, e := aes.NewCipher(key)
	if e != nil {
		return nil, e
	}
	g, e := cipher.NewGCM(block)
	if e != nil {
		return nil, e
	}
	nonce := make([]byte, g.NonceSize())
	if _, e = rand.Read(nonce); e != nil {
		return nil, e
	}
	out := append(append([]byte{}, backupMagic...), nonce...)
	return g.Seal(out, nonce, plain, backupMagic), nil
}
func openBackup(path string, b []byte) ([]byte, error) {
	if !bytes.HasPrefix(b, backupMagic) {
		return nil, fmt.Errorf("respaldo sin cifrado autenticado o formato inválido")
	}
	key, e := backupKey(path)
	if e != nil {
		return nil, e
	}
	block, e := aes.NewCipher(key)
	if e != nil {
		return nil, e
	}
	g, e := cipher.NewGCM(block)
	if e != nil {
		return nil, e
	}
	n := len(backupMagic)
	if len(b) < n+g.NonceSize()+g.Overhead() {
		return nil, fmt.Errorf("respaldo incompleto")
	}
	return g.Open(nil, b[n:n+g.NonceSize()], b[n+g.NonceSize():], backupMagic)
}
