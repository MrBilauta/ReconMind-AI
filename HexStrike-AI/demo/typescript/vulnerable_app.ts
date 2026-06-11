import { exec } from 'child_process';
import { Connection } from 'mysql2';
import * as fs from 'fs';
import axios from 'axios';
import * as crypto from 'crypto';

// Hardcoded secret
const JWT_KEY: string = "secret-key-12345-never-use-in-production-environments";

export function loadUserRecords(db: Connection, userId: string): void {
    // SQL Injection via template literal concatenation
    const query: string = `SELECT * FROM accounts WHERE owner_id = '${userId}'`;
    db.query(query, (err, results) => {
        console.log(results);
    });
}

export function executeDiagnose(cmd: string): void {
    // Command Injection
    exec(cmd, (error, stdout) => {
        console.log(stdout);
    });
}

export function viewUserDocument(docPath: string): void {
    // Path Traversal
    fs.readFile(docPath, 'utf8', (err, data) => {
        console.log(data);
    });
}

export async function fetchRemoteWebhook(targetUrl: string): Promise<void> {
    // SSRF
    const response = await axios.get(targetUrl);
    console.log(response.data);
}

export function computeMD5(inputString: string): string {
    // Weak Crypto md5 usage
    return crypto.createHash('md5').update(inputString).digest('hex');
}
