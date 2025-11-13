FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# Install services and PHP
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


# Configure FTP
RUN echo "local_enable=YES" >> /etc/vsftpd.conf
RUN echo "write_enable=YES" >> /etc/vsftpd.conf
RUN echo "listen=YES" >> /etc/vsftpd.conf
RUN echo "listen_ipv6=NO" >> /etc/vsftpd.conf

# Configure SSH
RUN mkdir /var/run/sshd
RUN echo 'root:hacker123' | chpasswd
RUN sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config

# Create web page
RUN echo "<h1>Target Machine - Vulnerable Web Server</h1><p>This is a test target for security scanning.</p>" > /var/www/html/index.html
# Enable directory listing vulnerability
RUN echo '<Directory /var/www/html/>' >> /etc/apache2/apache2.conf && \
    echo '    Options +Indexes +FollowSymLinks' >> /etc/apache2/apache2.conf && \
    echo '    AllowOverride All' >> /etc/apache2/apache2.conf && \
    echo '    Require all granted' >> /etc/apache2/apache2.conf && \
    echo '</Directory>' >> /etc/apache2/apache2.conf

# Remove security headers
RUN a2dismod headers || true

EXPOSE 80 22 3306 21 335 336 5672
COPY start.sh /start.sh
RUN sed -i 's/\r$//' /start.sh && chmod +x /start.sh
COPY init-db.sql /init-db.sql
COPY www/ /var/www/html/
RUN chmod +x /start.sh
# Initialize MySQL database
# RUN service mysql start && \
#     mysql < /init-db.sql && \
#     service mysql stop

CMD ["/start.sh"]

 