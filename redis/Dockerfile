FROM redis:7-alpine

# Copy custom Redis configuration
COPY redis.conf /etc/redis/redis.conf
COPY init-redis.sh /usr/local/bin/init-redis.sh

# Make init script executable
RUN chmod +x /usr/local/bin/init-redis.sh

# Create Redis user and set permissions
RUN addgroup -g 999 redis && adduser -D -s /bin/sh -u 999 -G redis redis

# Create directories for Redis
RUN mkdir -p /data /var/log/redis && \
    chown -R redis:redis /data /var/log/redis

# Expose Redis port (only within Docker network)
EXPOSE 6379

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD redis-cli ping || exit 1

# Switch to redis user
USER redis

# Start Redis with custom config
CMD ["redis-server", "/etc/redis/redis.conf"]