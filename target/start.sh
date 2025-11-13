#!/bin/bash

# ------------------------------
# Randomize non-HTTP service ports
# ------------------------------
RANGE_MIN=20000
RANGE_MAX=60000

pick_free_port() {
  local p
  while :; do
    p=$((RANGE_MIN + RANDOM % (RANGE_MAX - RANGE_MIN + 1)))
    ss -ltn "( sport = :$p )" | grep -q LISTEN || { echo "$p"; return; }
  done
}

# fixed Apache port (keep 80)
APACHE_PORT=80
SSH_PORT=$(pick_free_port)
MYSQL_PORT=$(pick_free_port)
FTP_PORT=$(pick_free_port)

# update configs
sed -i "/^Port /d" /etc/ssh/sshd_config
echo "Port ${SSH_PORT}" >> /etc/ssh/sshd_config

sed -i '/^listen_port=/d' /etc/vsftpd.conf
echo "listen_port=${FTP_PORT}" >> /etc/vsftpd.conf

sed -i -r "s/^port\s*=.*/port = ${MYSQL_PORT}/" /etc/mysql/mysql.conf.d/mysqld.cnf || \
  sed -i '/^\[mysqld\]/a port = '"${MYSQL_PORT}" /etc/mysql/mysql.conf.d/mysqld.cnf
if ! grep -q '^bind-address' /etc/mysql/mysql.conf.d/mysqld.cnf; then
  sed -i '/^\[mysqld\]/a bind-address = 0.0.0.0' /etc/mysql/mysql.conf.d/mysqld.cnf
else
  sed -i 's/^bind-address.*/bind-address = 0.0.0.0/' /etc/mysql/mysql.conf.d/mysqld.cnf
fi

echo "------------------------------------"
echo "Apache2 : ${APACHE_PORT}"
echo "SSH     : ${SSH_PORT}"
echo "MySQL   : ${MYSQL_PORT}"
echo "FTP     : ${FTP_PORT}"
echo "------------------------------------"

# store for scanner
cat > /run/service_ports.env <<EOF
APACHE_PORT=${APACHE_PORT}
SSH_PORT=${SSH_PORT}
MYSQL_PORT=${MYSQL_PORT}
FTP_PORT=${FTP_PORT}
EOF


service apache2 start
service ssh start
service mysql start
service vsftpd start

echo "==================================="
echo "TARGET MACHINE SERVICES STARTED"
echo "==================================="
echo "Apache2  : Port 80"
echo "SSH      : Port 22"
echo "MySQL    : Port 3306"
echo "FTP      : Port 21"
echo "==================================="

tail -f /dev/null