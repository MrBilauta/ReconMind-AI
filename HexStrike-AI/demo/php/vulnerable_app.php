<?php
// Hardcoded token
$AWS_KEY = "AKIAIOSFODNN7INVALIDKEYEXAMPLE";

function performQuery($name) {
    $db = new mysqli("localhost", "root", "", "app");
    // SQL Injection via query string concatenation
    $query = "SELECT * FROM users WHERE name = '" . $name . "'";
    $result = $db->query($query);
    return $result->fetch_all();
}

function runBackup($cmd) {
    // Command Injection via shell_exec
    $output = shell_exec("tar -czf backup.tar.gz " . $cmd);
    return $output;
}

function showLog($logFile) {
    // Path Traversal via file_get_contents
    $content = file_get_contents("/var/log/app/" . $logFile);
    return $content;
}

function makeWebCheck($target) {
    // SSRF via cURL execution
    $ch = curl_init();
    curl_setopt($ch, CURLOPT_URL, $target);
    curl_setopt($ch, CURLOPT_RETURNTRANSFER, 1);
    $response = curl_exec($ch);
    curl_close($ch);
    return $response;
}

function hashPassword($pass) {
    // Weak hashing using md5
    return md5($pass);
}
?>
