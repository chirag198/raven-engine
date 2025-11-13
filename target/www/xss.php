<?php
$q = isset($_GET['q']) ? $_GET['q'] : '';
?>
<!doctype html>
<html>
<head><title>Reflected XSS</title></head>
<body>
  <h2>Echo</h2>
  <form method="get">
    <input name="q" value="<?php echo htmlspecialchars($q); ?>"/>
    <input type="submit" value="Echo"/>
  </form>

  <div>
    <h3>Output</h3>
    <!-- INTENTIONALLY vulnerable: echoing without escaping in a separate param example -->
    <p id="result">You said: <?php echo $q; ?></p>
  </div>
  <p>Try: <code>&lt;script&gt;alert(1)&lt;/script&gt;</code></p>
</body>
</html>
