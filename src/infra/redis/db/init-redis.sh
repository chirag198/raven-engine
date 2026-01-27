#!/bin/sh

echo "================================================"
echo "REDIS CACHE SERVER INITIALIZATION"
echo "================================================"
echo "Redis Version: $(redis-server --version)"
echo "Configuration: /etc/redis/redis.conf"
echo "Data Directory: /data"
echo "Network: Internal Docker network only"
echo "================================================"

# Create log file
touch /var/log/redis/redis-server.log

# Start Redis server
exec redis-server /etc/redis/redis.conf