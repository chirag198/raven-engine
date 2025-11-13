<?php
$out = '';
if (isset($_GET['ping'])) {
    $host = $_GET['ping'];
    // INTENTIONALLY insecure: directly using shell exec on user input
    $out = shell_exec("ping -c 2 " . escapeshellcmd($host)); // minimal escaping for demo; remove to be more vulnerable
}
?>
<!doctype html>
<html>
<head><title>Command Injection Demo</title></head>
<body>
  <h2>Ping Host</h2>
  <form method="get">
    <input name="ping" value="<?php echo isset($_GET['ping']) ? htmlspecialchars($_GET['ping']) : '127.0.0.1'; ?>" />
    <input type="submit" value="Ping" />
  </form>

  <pre><?php echo htmlspecialchars($out); ?></pre>
  <p>Try payloads like: <code>127.0.0.1; ls -la /</code> (depending on escaping)</p>
</body>
</html>
