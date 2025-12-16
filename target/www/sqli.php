<?php
require 'config.php';

$q = isset($_GET['q']) ? $_GET['q'] : '';

if ($q !== '') {
    // INTENTIONALLY insecure: no escaping or prepared statements
    $sql = "SELECT id, username, email FROM users WHERE username LIKE '%$q%'";
    $res = $mysqli->query($sql);
}
?>
<!doctype html>
<html>
<head><title>SQL Injection Demo</title></head>
<body>
  <h2>Search users</h2>
  <form method="get">
    <input name="q" value="<?php echo htmlspecialchars($q); ?>" />
    <input type="submit" value="Search" />
  </form>

  <?php if (!empty($res)): ?>
    <h3>Results</h3>
    <ul>
      <?php while($row = $res->fetch_assoc()): ?>
        <li><?php echo $row['id'] . ' - ' . htmlspecialchars($row['username']) . ' - ' . htmlspecialchars($row['email']); ?></li>
      <?php endwhile; ?>
    </ul>
  <?php endif; ?>
  <p>Try payloads like: <code>' OR '1'='1</code> or <code>' UNION SELECT 1,@@version,@@datadir -- </code></p>
</body>
</html>
