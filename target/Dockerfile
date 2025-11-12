FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    apache2 \
    openssh-server \
    mysql-server \
    vsftpd \
    && rm -rf /var/lib/apt/lists/*

# Configure SSH
RUN mkdir /var/run/sshd
RUN echo 'root:hacker123' | chpasswd
RUN sed -i 's/#PermitRootLogin prohibit-password/PermitRootLogin yes/' /etc/ssh/sshd_config

# Configure FTP
RUN echo "local_enable=YES" >> /etc/vsftpd.conf
RUN echo "write_enable=YES" >> /etc/vsftpd.conf
RUN echo "listen=YES" >> /etc/vsftpd.conf
RUN echo "listen_ipv6=NO" >> /etc/vsftpd.conf

# Create web page
RUN echo "<h1>Target Machine - Vulnerable Web Server</h1><p>This is a test target for security scanning.</p>" > /var/www/html/index.html

EXPOSE 80 22 3306 21

COPY start.sh /start.sh
RUN chmod +x /start.sh

CMD ["/start.sh"]