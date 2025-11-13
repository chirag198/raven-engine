<?php
require '../config.php';
$res = $mysqli->query("SELECT username, password, email FROM users");
?>
<!doctype html>
<html><head><title>Admin Dashboard</title></head><body>
<h2>🔒 Admin Dashboard - User Management</h2>
<!-- Default credentials: admin / admin123 -->
<table border="1" style="width:100%">
<tr><th>ID</th><th>Username</th><th>Password (Plaintext)</th><th>Email</th></tr>
<?php while($r = $res->fetch_assoc()): ?>
  <tr>
    <td><?php echo htmlspecialchars($r['id'] ?? 'N/A'); ?></td>
    <td><?php echo htmlspecialchars($r['username']); ?></td>
    <td><?php echo htmlspecialchars($r['password']); ?></td>
    <td><?php echo htmlspecialchars($r['email']); ?></td>
  </tr>
<?php endwhile; ?>
</table>
</body></html>