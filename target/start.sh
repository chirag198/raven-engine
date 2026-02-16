#!/bin/bash

# ------------------------------
# CONFIG (from environment or defaults)
# ------------------------------
RANGE_MIN=${RANDOM_PORT_MIN:-20000}
RANGE_MAX=${RANDOM_PORT_MAX:-60000}

STATIC_APACHE_PORT=${APACHE_PORT:-80}
STATIC_MYSQL_PORT=${MYSQL_PORT:-3306}

MIN_RANDOM_PORTS=${MIN_RANDOM_PORTS:-3}
MAX_RANDOM_PORTS=${MAX_RANDOM_PORTS:-7}

# ------------------------------
# FUNCTIONS
# ------------------------------
pick_free_port() {
  local p
  while :; do
    p=$((RANGE_MIN + RANDOM % (RANGE_MAX - RANGE_MIN + 1)))
    ss -ltn "( sport = :$p )" | grep -q LISTEN || { echo "$p"; return; }
  done
}

# Random count (3–7)
RANDOM_COUNT=$(( MIN_RANDOM_PORTS + RANDOM % (MAX_RANDOM_PORTS - MIN_RANDOM_PORTS + 1) ))

# Pick random ports
RANDOM_PORTS=()
for ((i=0; i<RANDOM_COUNT; i++)); do
    RANDOM_PORTS+=("$(pick_free_port)")
done

# ------------------------------
# PRINT VALUES
# ------------------------------
echo "===================================="
echo "Static Ports:"
echo "  Apache : ${STATIC_APACHE_PORT}"
echo "  MySQL  : ${STATIC_MYSQL_PORT}"
echo
echo "Random Dummy Ports ($RANDOM_COUNT):"
printf "  %s\n" "${RANDOM_PORTS[@]}"
echo "===================================="

# ------------------------------
# Start main services
# ------------------------------
echo "Starting main services..."
service apache2 start
service ssh start
service vsftpd start
service mysql start

# Give services time to start
sleep 2

# ------------------------------
# Open dummy random listeners
# ------------------------------
echo "Opening random port listeners..."
for PORT in "${RANDOM_PORTS[@]}"; do
    echo "  Starting listener on port $PORT"
    # Use nc (netcat-openbsd) to listen on each random port
    # -l: listen mode, -k: keep listening after disconnect
    # 0.0.0.0: bind to all interfaces, PORT: port number
    nohup nc -lk 0.0.0.0 "$PORT" >/dev/null 2>&1 &
    # Store PID for potential cleanup
    NC_PID=$!
    echo "    Listener started (PID: $NC_PID)"
done

# Give nc listeners time to bind
sleep 1

# Verify listeners are running
echo "Verifying listeners..."
for PORT in "${RANDOM_PORTS[@]}"; do
    if ss -ltn | grep -q ":${PORT} "; then
        echo "  ✓ Port $PORT is LISTENING"
    else
        echo "  ✗ Port $PORT is NOT listening (retrying...)"
        # Retry once
        nohup nc -lk 0.0.0.0 "$PORT" >/dev/null 2>&1 &
        sleep 0.5
    fi
done

# ------------------------------
# Store ports for scanner
# ------------------------------
{
echo "APACHE_PORT=${STATIC_APACHE_PORT}"
echo "MYSQL_PORT=${STATIC_MYSQL_PORT}"
idx=1
for PORT in "${RANDOM_PORTS[@]}"; do
    echo "RANDOM_PORT_${idx}=${PORT}"
    ((idx++))
done
} > /run/service_ports.env

echo "==================================="
echo "TARGET MACHINE SERVICES STARTED"
echo "Static Ports:"
echo "  Apache  : 80"
echo "  MySQL   : 3306"
echo
echo "Random ports:"
printf "  %s\n" "${RANDOM_PORTS[@]}"
echo "==================================="

tail -f /dev/null
