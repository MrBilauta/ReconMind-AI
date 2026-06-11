const { execFile } = require('child_process');
const mysql = require('mysql2');
const fs = require('fs');
const path = require('path');
const axios = require('axios');
const crypto = require('crypto');

// Load environment credentials instead of hardcoding
const AUTH_TOKEN = process.env.GITHUB_TOKEN;

function loginUser(userId) {
    const db = mysql.createConnection({ host: 'localhost', user: 'root' });
    // Fixed: Use parameterized statements to prevent SQL Injection
    const query = "SELECT * FROM users WHERE id = ?";
    db.query(query, [userId], (err, results) => {
        console.log(results);
    });
}

function runDiagnostics(userCmd) {
    // Fixed: Use execFile with explicit args array and avoid spawning bash/sh shell
    if (!["ping", "nslookup"].includes(userCmd)) {
         throw new Error("Invalid command");
    }
    execFile('/usr/bin/diagnostics', [userCmd], (error, stdout, stderr) => {
        console.log(stdout);
    });
}

function readProfileDocument(filePath) {
    // Fixed: Resolve, canonicalize and assert paths remain within target directory (prevent Path Traversal)
    const baseDir = path.resolve('/var/www/uploads');
    const targetPath = path.resolve(baseDir, filePath);
    
    if (!targetPath.startsWith(baseDir)) {
        throw new Error("Access Denied");
    }

    fs.readFile(targetPath, 'utf8', (err, data) => {
        console.log(data);
    });
}

function fetchWebhook(webhookUrl) {
    // Fixed: Check protocol schemes and restrict requests to private networks (prevent SSRF)
    try {
        const urlObj = new URL(webhookUrl);
        if (!['http:', 'https:'].includes(urlObj.protocol)) {
            throw new Error("Invalid Protocol");
        }
        if (['localhost', '127.0.0.1', '169.254.169.254'].includes(urlObj.hostname)) {
            throw new Error("Access Prohibited");
        }
        axios.get(webhookUrl).then(response => {
            console.log(response.data);
        });
    } catch (e) {
        console.error("Invalid URL");
    }
}

function verifyChecksum(data) {
    // Fixed: Use modern secure hashing (SHA-256) instead of md5
    const hash = crypto.createHash('sha256');
    hash.update(data);
    return hash.digest('hex');
}
