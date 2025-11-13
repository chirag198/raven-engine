FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# ========================================
# SYSTEM PACKAGES (CHANGES RARELY)
# ========================================
RUN apt-get update && apt-get install -y \
    apache2 \
    php \
    libapache2-mod-php \
    php-mysql \
    openssh-server \
    mysql-server \
    vsftpd \
    wget \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# ========================================
# SERVICE CONFIGURATION (CHANGES RARELY)
# ========================================
# Configure FTP
RUN echo "local_enable=YES" >> /etc/vsftpd.conf && \
    echo "write_enable=YES" >> /etc/vsftpd.conf && \
    echo "listen=YES" >> /etc/vsftpd.conf && \
    echo "listen_ipv6=NO" >> /etc/vsftpd.conf

# Configure SSH
RUN mkdir /var/run/sshd && \
    echo 'root:hacker123' | chpasswd && \
    sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config

# Configure Apache
RUN echo '<Directory /var/www/html/>' >> /etc/apache2/apache2.conf && \
    echo '    Options +Indexes +FollowSymLinks' >> /etc/apache2/apache2.conf && \
    echo '    AllowOverride All' >> /etc/apache2/apache2.conf && \
    echo '    Require all granted' >> /etc/apache2/apache2.conf && \
    echo '</Directory>' >> /etc/apache2/apache2.conf

# Remove security headers
RUN a2dismod headers || true

# ========================================
# DATABASE SETUP (CHANGES RARELY)
# ========================================
COPY init-db.sql /init-db.sql
RUN service mysql start && \
    mysql < /init-db.sql && \
    service mysql stop

# ========================================
# APPLICATION FILES (CHANGES OFTEN)
# ========================================
COPY start.sh /start.sh
RUN chmod +x /start.sh

COPY www/ /var/www/html/

# Create basic index if not exists
RUN echo "<h1>Target Machine - Vulnerable Web Server</h1><p>This is a test target for security scanning.</p>" > /var/www/html/index.html || true

EXPOSE 80 22 3306 21 335 336 5672

CMD ["/start.sh"]