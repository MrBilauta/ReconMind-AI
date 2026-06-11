package main

import (
	"crypto/sha256"
	"database/sql"
	"errors"
	"io/ioutil"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
)

// Read secret from environment variables
var SlackToken = os.Getenv("SLACK_API_TOKEN")

func queryUser(db *sql.DB, username string) {
	// Fixed: Use placeholders ($1 or ?) to prevent SQL Injection
	rows, err := db.Query("SELECT * FROM users WHERE username = ?", username)
	if err == nil {
		defer rows.Close()
	}
}

func executePing(ipAddress string) {
	// Fixed: Run the executable directly without spawning a shell, passing arguments as slice parameters
	// Also validate input bounds
	if strings.ContainsAny(ipAddress, ";|&`$") {
		return
	}
	cmd := exec.Command("ping", "-c", "1", ipAddress)
	cmd.Run()
}

func readUserFile(filePath string) ([]byte, error) {
	// Fixed: filepath.Clean and target path confinement boundary verification (prevent Path Traversal)
	baseDir, _ := filepath.Abs("/var/www/uploads")
	targetPath, err := filepath.Abs(filepath.Join(baseDir, filePath))
	if err != nil {
		return nil, err
	}
	
	if !strings.HasPrefix(targetPath, baseDir) {
		return nil, errors.New("Access Denied")
	}
	
	file, err := os.Open(targetPath)
	if err != nil {
		return nil, err
	}
	defer file.Close()
	return ioutil.ReadAll(file)
}

func requestStatus(userUrl string) {
	// Fixed: Parse and restrict requests to remote domains only (prevent SSRF)
	parsedUrl, err := url.Parse(userUrl)
	if err != nil {
		return
	}
	
	if parsedUrl.Scheme != "http" && parsedUrl.Scheme != "https" {
		return
	}
	
	hostname := strings.ToLower(parsedUrl.Hostname())
	if hostname == "localhost" || hostname == "127.0.0.1" || hostname == "169.254.169.254" {
		return
	}
	
	resp, err := http.Get(userUrl)
	if err == nil {
		defer resp.Body.Close()
	}
}

func calculateSHA256(data string) []byte {
	// Fixed: Use strong cryptographic SHA-256 algorithm instead of MD5
	hasher := sha256.New()
	hasher.Write([]byte(data))
	return hasher.Sum(nil)
}

func main() {}
