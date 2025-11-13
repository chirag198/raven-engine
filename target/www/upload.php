<?php
$upload_dir = __DIR__ . '/uploads';
if (!is_dir($upload_dir)) mkdir($upload_dir, 0777, true);

$msg = '';
if ($_SERVER['REQUEST_METHOD'] === 'POST' && !empty($_FILES['file'])) {
    $target = $upload_dir . '/' . basename($_FILES['file']['name']);
    // INTENTIONALLY minimal checks: allows any file types and overwrites
    if (move_uploaded_file($_FILES['file']['tmp_name'], $target)) {
        $msg = "File uploaded: " . htmlspecialchars(basename($_FILES['file']['name']));
    } else {
        $msg = "Upload failed";
    }
}
?>
<!doctype html>
<html>
<head><title>Insecure Upload</title></head>
<body>
  <h2>Upload a file</h2>
  <?php if ($msg): ?><p><?php echo $msg; ?></p><?php endif; ?>
  <form method="post" enctype="multipart/form-data">
    <input type="file" name="file" />
    <input type="submit" value="Upload" />
  </form>
  <p>Uploads saved in <code>/var/www/html/uploads</code></p>
</body>
</html>
