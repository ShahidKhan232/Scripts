# System Health Monitoring Script

Bash script to check CPU, memory, disk usage, and the presence of specific processes. Logs messages to console and to a log file.

## Features
- CPU, memory, and disk utilization checks with thresholds
- Process presence monitoring (`MONITORED_PROCESSES` array)
- Logs to console and to a file (`LOGFILE`), with ALERT/INFO levels
- Skips tmpfs/devtmpfs when evaluating disk usage

## Requirements
- Linux with `/proc` available (tested on bash)
- Permissions to read `/proc` and to write the configured log file directory

## Configuration
Edit the variables near the top of the script:
- `LOGFILE`: where alerts are written (default `/var/log/sys_health_monitor.log`)
- `CPU_THRESHOLD`, `MEM_THRESHOLD`, `DISK_THRESHOLD`: percentage limits that trigger alerts
- `MONITORED_PROCESSES`: list of process names to verify via `pgrep -x`
- `SILENT`: set to `true` to suppress console output and log only to file

## Usage
From the `System Health Monitoring Script` directory:
```bash
# Run once
./sys_health_monitor.sh

# Run with custom log location
LOGFILE="$HOME/sys_health.log" ./sys_health_monitor.sh
```

### Scheduling (cron example)
Add an entry to run every 5 minutes:
```bash
*/5 * * * * /path/to/sys_health_monitor.sh >> /var/log/sys_health_monitor.cron.log 2>&1
```

## Output
- Logs lines like `YYYY-MM-DD HH:MM:SS [ALERT] CPU usage high: 85% (threshold 40%)`
- Includes alerts for high CPU, memory, disk usage, and missing monitored processes
- Info messages are logged when metrics are within thresholds

## Notes
- Disk check ignores `tmpfs` and `devtmpfs` entries.
- If the log file cannot be created, the script exits with an error message.
- Threshold comparisons use integer percentages; disk uses `df` `Use%` values.
