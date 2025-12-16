<?php
require 'config.php';

// Handle form submission
if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $name = $_POST['name'] ?? 'Anonymous';
    $msg = $_POST['message'] ?? '';
    
    // INTENTIONALLY VULNERABLE: No sanitization!
    $stmt = $mysqli->prepare("INSERT INTO comments (name, message) VALUES (?, ?)");
    $stmt->bind_param('ss', $name, $msg);
    $stmt->execute();
}

// Fetch all comments
$comments = $mysqli->query("SELECT * FROM comments ORDER BY created_at DESC");
?>
<!doctype html>
<html>
<head><title>User Comments - Stored XSS</title></head>
<body>
  <h2>💬 User Comments</h2>
  
  <form method="post">
    <input name="name" placeholder="Your name" required /><br>
    <textarea name="message" placeholder="Your comment" required rows="4" cols="50"></textarea><br>
    <input type="submit" value="Post Comment" />
  </form>
  
  <hr>
  <h3>Recent Comments:</h3>
  <?php while($c = $comments->fetch_assoc()): ?>
    <div style="border:1px solid #ccc; padding:10px; margin:10px 0;">
      <!-- INTENTIONALLY VULNERABLE: Direct output without escaping -->
      <strong><?php echo $c['name']; ?></strong> - 
      <small><?php echo $c['created_at']; ?></small><br>
      <p><?php echo $c['message']; ?></p>
    </div>
  <?php endwhile; ?>
  
  <p><em>Try payloads like:</em> <code>&lt;script&gt;alert('XSS')&lt;/script&gt;</code></p>
</body>
</html>