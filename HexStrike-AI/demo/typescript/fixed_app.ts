import { execFile } from 'child_process';
import { Connection } from 'mysql2';
import * as fs from 'fs';
import * as path from 'path';
import axios from 'axios';
import * as crypto from 'crypto';

// Use environment configs
const JWT_KEY: string = process.env.JWT_SECRET || "";

export function loadUserRecords(db: Connection, userId: string): void {
    // Fixed: Use parameterized inputs
    const query: string = "SELECT * FROM accounts WHERE owner_id = ?";
    db.query(query, [userId], (err, results) => {
        console.log(results);
    });
}

export function executeDiagnose(cmd: string): void {
    // Fixed: enforce commands bounds and use execFile without shell
    if (!["ping", "nslookup"].includes(cmd)) {
         throw new Error("Invalid command");
    }
    execFile('/usr/bin/diagnostics', [cmd], (error, stdout) => {
        console.log(stdout);
    });
}

export function viewUserDocument(docPath: string): void {
    // Fixed: Resolved path checking to prevent traversal
    const baseDir: string = path.resolve('/var/www/uploads');
    const targetPath: string = path.resolve(baseDir, docPath);
    
    if (!targetPath.startsWith(baseDir)) {
        throw new Error("Access Denied");
    }

    fs.readFile(targetPath, 'utf8', (err, data) => {
        console.log(data);
    });
}

export async function fetchRemoteWebhook(targetUrl: string): Promise<void> {
    // Fixed: URL validation controls
    try {
        const urlObj: URL = new URL(targetUrl);
        if (!['http:', 'https:'].includes(urlObj.protocol)) {
            throw new Error("Invalid Protocol");
        }
        if (['localhost', '127.0.0.1', '169.254.169.254'].includes(urlObj.hostname)) {
            throw new Error("Access Prohibited");
        }
        const response = await axios.get(targetUrl);
        console.log(response.data);
    } catch (e) {
        console.error("SSRF Protection blocked request");
    }
}

export function computeMD5(inputString: string): string {
    // Fixed: SHA-256 secure hashing
    return crypto.createHash('sha256').update(inputString).digest('hex');
}
