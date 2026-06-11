<?php
// Load secret key from system environment variables
$AWS_KEY = getenv("AWS_ACCESS_KEY_ID");

function performQuery($name) {
    // Fixed: Use PDO prepared statements to mitigate SQL Injection
    $pdo = new PDO("mysql:host=localhost;dbname=app", "root", "");
    $stmt = $pdo->prepare("SELECT * FROM users WHERE name = :name");
    $stmt->execute(['name' => $name]);
    return $stmt->fetchAll();
}

function runBackup($cmd) {
    // Fixed: Use escapeshellarg to prevent Command Injection, and validate arguments
    if (!in_array($cmd, ["/var/www/html", "/var/www/uploads"])) {
        throw new Exception("Invalid target path");
    }
    $escapedCmd = escapeshellarg($cmd);
    $output = shell_exec("tar -czf backup.tar.gz " . $escapedCmd);
    return $output;
}

function showLog($logFile) {
    // Fixed: Sanitize the file path and verify base directory constraint (prevent Path Traversal)
    $baseDir = "/var/log/app/";
    $realBase = realpath($baseDir);
    $realTarget = realpath($baseDir . $logFile);
    
    if ($realTarget === false || strpos($realTarget, $realBase) !== 0) {
        throw new Exception("Access Denied");
    }
    
    return file_get_contents($realTarget);
}

function makeWebCheck($target) {
    // Fixed: Parse and restrict requests to remote domains only (mitigate SSRF)
    $urlParts = parse_url($target);
    if (!in_array($urlParts['scheme'], ['http', 'https'])) {
        throw new Exception("Invalid scheme");
    }
    if (in_array(strtolower($urlParts['host']), ['localhost', '127.0.0.1', '169.254.169.254'])) {
        throw new Exception("Access Denied");
    }
    
    $ch = curl_init();
    curl_setopt($ch, CURLOPT_URL, $target);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, 1);
    $response = curl_exec($ch);
    curl_close($ch);
    return $response;
}

function hashPassword($pass) {
    // Fixed: Use secure bcrypt hashing instead of md5
    return password_hash($pass, PASSWORD_BCRYPT);
}
?>
