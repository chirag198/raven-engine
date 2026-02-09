<?php
require 'config.php';
$res = $mysqli->query("SELECT username, password, email FROM users");
?>
<!doctype html>
<html><head><title>Admin</title></head><body>
<h2>Admin - user list (plaintext passwords)</h2>
<table border="1">
<tr><th>user</th><th>password</th><th>email</th></tr>
<?php while($r = $res->fetch_assoc()): ?>
  <tr>
    <td><?php echo htmlspecialchars($r['username']); ?></td>
    <td><?php echo htmlspecialchars($r['password']); ?></td>
    <td><?php echo htmlspecialchars($r['email']); ?></td>
  </tr>
<?php endwhile; ?>
</table>
</body></html>
