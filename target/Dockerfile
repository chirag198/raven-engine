FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

# -----------------------------------------
# Packages
# -----------------------------------------
RUN apt-get update && apt-get install -y \
    apache2 \
    php \
    libapache2-mod-php \
    php-mysql \
    openssh-server \
    mysql-server \
    vsftpd \
    netcat \
    wget \
    unzip \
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
RUN service mysql start && mysql < /init-db.sql && service mysql stop

# -----------------------------------------
# App Files
# -----------------------------------------
COPY start.sh /start.sh
RUN chmod +x /start.sh

COPY www/ /var/www/html/

RUN echo "<h1>Target Machine</h1>" > /var/www/html/index.html

# -----------------------------------------
# Expose ONLY static ports
# -----------------------------------------
EXPOSE 80 3306

CMD ["/start.sh"]
