<?php
// Remove secure header - intentionally vulnerable!
?>
<!doctype html>
<html>
  <head><title>Vulnerable Target</title></head>
  <body>
    <!-- 
    TODO: Remove before production!
    Admin Panel: /admin/
    Credentials: admin / admin123
    Database: root / (no password)
    FTP: ftpuser / ftp123
    SSH: root / hacker123
    -->
    
    <h1>Vulnerable Web App</h1>
    <ul>
      <li><a href="sqli.php">SQL Injection Demo</a></li>
      <li><a href="xss.php">Reflected XSS Demo</a></li>
      <li><a href="upload.php">Insecure File Upload Demo</a></li>
      <li><a href="cmd.php">Command Injection Demo</a></li>
      <li><a href="comments.php">User Comments (Stored XSS)</a></li>
      <li><a href="admin.php">Admin (simple)</a></li>
    </ul>
    
    <!-- API Endpoint: /api/users.json -->
    <!-- Backup files in /backups/ directory -->
  </body>
</html>