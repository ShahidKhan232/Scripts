# Scripts Collection

Two utility tools in this workspace:

1) Log Analyzer
- Purpose: Analyze Apache/Nginx combined-format access logs (totals, status codes, top URLs/IPs/referrers/user-agents, per-day/hour summaries).
- Location: Log Analyzer/log_analyzer.py
- Quick run (PowerShell):
  ```powershell
  cd "Log Analyzer"
  python .\log_analyzer.py .\access.log --top 10 --since 2025-12-01 --until 2025-12-11 --output .\output\report.txt
  ```
- More details: see Log Analyzer/README.md

2) System Health Monitoring Script
- Purpose: Bash script to check CPU, memory, disk thresholds and required processes; logs INFO/ALERT to console and file.
- Location: System Health Monitoring Script/sys_health_monitor.sh
- Quick run (bash):
  ```bash
  cd "System Health Monitoring Script"
  ./sys_health_monitor.sh
  ```
- Cron example (every 5 minutes):
  ```bash
  */5 * * * * /path/to/sys_health_monitor.sh >> /var/log/sys_health_monitor.cron.log 2>&1
  ```
- More details: see System Health Monitoring Script/README.md

## Requirements at a glance
- Log Analyzer: Python 3.7+
- System Health Monitoring Script: Linux with bash, /proc available, write access to log file location

## Tips
- Keep outputs under each tool's output/ directory.
- For Windows, run the Python script with `python` and ensure logs are accessible; the bash monitor expects a Linux environment.
