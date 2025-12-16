FROM redis:7-alpine

# Install Python for management scripts
RUN apk add --no-cache python3 py3-pip py3-redis

# Copy Redis configuration and scripts
COPY redis.conf /etc/redis/redis.conf
COPY init-redis.sh /usr/local/bin/init-redis.sh
COPY redis_manager.py /usr/local/bin/redis_manager.py
COPY mocks/ /mocks/

# Make scripts executable
RUN chmod +x /usr/local/bin/init-redis.sh && \
    chmod +x /mocks/populate_redis.py && \
    chmod +x /mocks/cleanup_redis.py

# Create directories and set permissions (redis user already exists)
RUN mkdir -p /data /var/log/redis && \
    chown -R redis:redis /data /var/log/redis /etc/redis /mocks /usr/local/bin/init-redis.sh

# Expose Redis port (only within Docker network)
EXPOSE 6379

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD redis-cli ping || exit 1

# Switch to redis user
USER redis

# Start Redis with custom config
CMD ["redis-server", "/etc/redis/redis.conf"]