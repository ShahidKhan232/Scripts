#!/usr/bin/env bash
#
# sys_health_monitor.sh
# Monitors CPU, Memory, Disk, and specific processes.
# Logs alerts to console and to a log file.
#
# Usage:
#   ./sys_health_monitor.sh
# Configure thresholds and monitored processes below.

#### CONFIGURATION ####
LOGFILE="/var/log/sys_health_monitor.log"     
CPU_THRESHOLD=40        
MEM_THRESHOLD=40       
DISK_THRESHOLD=40      

MONITORED_PROCESSES=("sshd" "nginx" "mysqld")  
SILENT=false            
##### END CONFIG #####

timestamp() { date +"%Y-%m-%d %H:%M:%S"; }

log() {
  local level="$1"; shift
  local msg="$*"
  echo "$(timestamp) [$level] $msg" >> "$LOGFILE"
  if [ "$SILENT" = false ]; then
    echo "$(timestamp) [$level] $msg"
  fi
}

# Ensure logfile exists & writable
mkdir -p "$(dirname "$LOGFILE")" 2>/dev/null || true
touch "$LOGFILE" 2>/dev/null || { echo "Cannot create log file $LOGFILE (permission?). Exiting."; exit 2; }

################ CPU check using /proc/stat (works without extra packages) ################
cpu_usage_percent() {
  local cpu1=($(awk '/^cpu /{for (i=2;i<=NF;i++) printf $i " "; print ""}' /proc/stat))
  local idle1=${cpu1[3]}
  local total1=0
  for v in "${cpu1[@]}"; do total1=$((total1 + v)); done

  sleep 1

  local cpu2=($(awk '/^cpu /{for (i=2;i<=NF;i++) printf $i " "; print ""}' /proc/stat))
  local idle2=${cpu2[3]}
  local total2=0
  for v in "${cpu2[@]}"; do total2=$((total2 + v)); done

  local diff_idle=$((idle2 - idle1))
  local diff_total=$((total2 - total1))
  if [ "$diff_total" -eq 0 ]; then
    echo 0
    return
  fi

  # usage% = (1 - idle_diff/total_diff) * 100
  local used=$((diff_total - diff_idle))
  local percent=$(( (used * 100) / diff_total ))
  echo "$percent"
}

################ Memory check ################
memory_usage_percent() {
  # Use /proc/meminfo
  local mem_total=$(awk '/MemTotal/ {print $2}' /proc/meminfo)  # in kB
  local mem_available=$(awk '/MemAvailable/ {print $2}' /proc/meminfo)  # in kB
  if [ -z "$mem_total" ] || [ -z "$mem_available" ]; then
    echo 0
    return
  fi
  local mem_used=$((mem_total - mem_available))
  local percent=$(( (mem_used * 100) / mem_total ))
  echo "$percent"
}

################ Disk check ################
disk_alerts() {
  df -P --block-size=1K | awk 'NR>1 {
    if ($1 ~ /^tmpfs/ || $1 ~ /^devtmpfs/) next;
    usedp = $5;
    sub("%","",usedp);
    if (usedp >= THRESH) {
      printf "%s %s %s %s%%\n", $1, $6, $4, usedp;
    }
  }' THRESH="$DISK_THRESHOLD"
}

################ Process check ################
process_alerts() {
  local missing=()
  for proc in "${MONITORED_PROCESSES[@]}"; do
    if ! pgrep -x "$proc" >/dev/null 2>&1; then
      missing+=("$proc")
    fi
  done
  if [ "${#missing[@]}" -gt 0 ]; then
    echo "${missing[@]}"
  else
    return 1
  fi
}

################ Main ################
main() {
  # CPU
  cpu_pct=$(cpu_usage_percent)
  if [ "$cpu_pct" -ge "$CPU_THRESHOLD" ]; then
    log "ALERT" "CPU usage high: ${cpu_pct}% (threshold ${CPU_THRESHOLD}%)"
  else
    log "INFO" "CPU usage OK: ${cpu_pct}%"
  fi

  # Memory
  mem_pct=$(memory_usage_percent)
  if [ "$mem_pct" -ge "$MEM_THRESHOLD" ]; then
    log "ALERT" "Memory usage high: ${mem_pct}% (threshold ${MEM_THRESHOLD}%)"
  else
    log "INFO" "Memory usage OK: ${mem_pct}%"
  fi

  # Disk
  disk_lines=$(disk_alerts)
  if [ -n "$disk_lines" ]; then
    while IFS= read -r line; do
      log "ALERT" "Disk usage high: $line"
    done <<< "$disk_lines"
  else
    log "INFO" "Disk usage OK (all filesystems under ${DISK_THRESHOLD}%)"
  fi

  # Processes
  if missing=$(process_alerts); then
    log "ALERT" "Monitored process(es) not running: $missing"
  else
    log "INFO" "All monitored processes running: ${MONITORED_PROCESSES[*]}"
  fi
}

# Run main
main
