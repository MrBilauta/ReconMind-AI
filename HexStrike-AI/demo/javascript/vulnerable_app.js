const { exec } = require('child_process');
const mysql = require('mysql2');
const fs = require('fs');
const axios = require('axios');
const crypto = require('crypto');

// Hardcoded GITHUB Token
const AUTH_TOKEN = "ghp_securetokendemo1234567890abcdefghijkl";

function loginUser(userId) {
    const db = mysql.createConnection({ host: 'localhost', user: 'root' });
    // SQL Injection via query string concatenation
    const query = "SELECT * FROM users WHERE id = " + userId;
    db.query(query, (err, results) => {
        console.log(results);
    });
}

function runDiagnostics(userCmd) {
    // Command Injection via child_process.exec
    exec(userCmd, (error, stdout, stderr) => {
        console.log(stdout);
    });
}

function readProfileDocument(filePath) {
    // Path Traversal via fs.readFile
    fs.readFile(filePath, 'utf8', (err, data) => {
        console.log(data);
    });
}

function fetchWebhook(webhookUrl) {
    // SSRF via axios.get
    axios.get(webhookUrl).then(response => {
        console.log(response.data);
    });
}

function verifyChecksum(data) {
    // Weak Crypto using md5 hashing
    const hash = crypto.createHash('md5');
    hash.update(data);
    return hash.digest('hex');
}
