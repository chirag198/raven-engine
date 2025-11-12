#!/bin/bash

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