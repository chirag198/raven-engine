FROM debian:12-slim

ENV DEBIAN_FRONTEND=noninteractive

# -----------------------------------------
# Build Arguments & Environment Variables
# -----------------------------------------
# Static service ports
ARG APACHE_PORT=80
ARG MYSQL_PORT=3306

# Random port range for dummy services
ARG RANDOM_PORT_MIN=20000
ARG RANDOM_PORT_MAX=60000
ARG MIN_RANDOM_PORTS=3
ARG MAX_RANDOM_PORTS=7

# Convert to environment variables for runtime
ENV APACHE_PORT=${APACHE_PORT}
ENV MYSQL_PORT=${MYSQL_PORT}
ENV RANDOM_PORT_MIN=${RANDOM_PORT_MIN}
ENV RANDOM_PORT_MAX=${RANDOM_PORT_MAX}
ENV MIN_RANDOM_PORTS=${MIN_RANDOM_PORTS}
ENV MAX_RANDOM_PORTS=${MAX_RANDOM_PORTS}

# -----------------------------------------
# Packages
# -----------------------------------------
RUN apt-get update && apt-get install -y \
    apache2 \
    php \
    libapache2-mod-php \
    php-mysql \
    openssh-server \
    mariadb-server \
    vsftpd \
    netcat-openbsd \
    wget \
    unzip \
    iptables \
    && rm -rf /var/lib/apt/lists/*

# -----------------------------------------
# Apache Config
# -----------------------------------------
RUN echo '<Directory /var/www/html/>' >> /etc/apache2/apache2.conf && \
    echo '    Options +Indexes +FollowSymLinks' >> /etc/apache2/apache2.conf && \
    echo '    AllowOverride All' >> /etc/apache2/apache2.conf && \
    echo '    Require all granted' >> /etc/apache2/apache2.conf && \
    echo '</Directory>' >> /etc/apache2/apache2.conf

RUN a2dismod headers || true

# -----------------------------------------
# MySQL Init
# -----------------------------------------
COPY init-db.sql /init-db.sql
RUN service mariadb start && sleep 2 && mysql < /init-db.sql; service mariadb stop

# -----------------------------------------
# App Files
# -----------------------------------------
COPY start.sh /start.sh
RUN chmod +x /start.sh

COPY www/ /var/www/html/

RUN echo "<h1>Target Machine</h1>" > /var/www/html/index.html

# -----------------------------------------
# Expose static ports + random port range
# -----------------------------------------
# NOTE: These EXPOSE statements are for documentation only.
# Ports are NOT mapped to host in docker-compose.yml
# Only accessible from within Docker network (raven-network)
# This ensures security tools (nmap, nikto) remain isolated

# Static service ports
EXPOSE ${APACHE_PORT} ${MYSQL_PORT}

# SSH and FTP
EXPOSE 22 21

# Random port range (dynamically allocated at runtime)
# Individual ports are opened by start.sh script
EXPOSE ${RANDOM_PORT_MIN}-${RANDOM_PORT_MAX}

CMD ["/start.sh"]
