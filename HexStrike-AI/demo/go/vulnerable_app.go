package main

import (
	"crypto/md5"
	"database/sql"
	"fmt"
	"io/ioutil"
	"net/http"
	"os"
	"os/exec"
)

// Hardcoded Token
const SlackToken = "xoxb-123456789012-123456789012-abcdefghijklmnopqrstuvwx"

func queryUser(db *sql.DB, username string) {
	// SQL Injection via fmt.Sprintf query concatenation
	query := fmt.Sprintf("SELECT * FROM users WHERE username = '%s'", username)
	rows, err := db.Query(query)
	if err == nil {
		defer rows.Close()
	}
}

func executePing(ipAddress string) {
	// Command Injection via exec.Command running in shell context
	cmd := exec.Command("sh", "-c", "ping -c 1 "+ipAddress)
	cmd.Run()
}

func readUserFile(filePath string) ([]byte, error) {
	// Path Traversal via os.Open
	file, err := os.Open(filePath)
	if err != nil {
		return nil, err
	}
	defer file.Close()
	return ioutil.ReadAll(file)
}

func requestStatus(userUrl string) {
	// SSRF via http.Get
	resp, err := http.Get(userUrl)
	if err == nil {
		defer resp.Body.Close()
	}
}

func calculateMD5(data string) []byte {
	// Weak Crypto via md5
	hasher := md5.New()
	hasher.Write([]byte(data))
	return hasher.Sum(nil)
}

func main() {}
