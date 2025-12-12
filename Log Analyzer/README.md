# Log Analyzer

Analyze Apache/Nginx combined-format access logs and produce a concise summary: totals, status code counts, top URLs, IPs, referrers, user-agents, and simple time-series (per day/hour).

## Features
- Total requests and malformed line count
- Status code distribution (404 highlighted by default)
- Top N requested URL paths (query stripped)
- Top N client IPs, referrers, and user-agents
- Requests per day and per hour (top 10 busiest hours)
- Supports multiple files, stdin (`-`), and gzipped logs (`*.log.gz`)
- Date/time filtering via `--since` / `--until`
- Optional output to a file with `--output`

## Requirements
- Python 3.7+

## Installation
No installation required. Use the system Python.

On Windows (PowerShell):
```powershell
python --version
```
Ensure it is Python 3.7 or newer. Then run the script.

## Usage
From the `Log Analyzer` directory:
```powershell
# Basic usage
python .\log_analyzer.py .\access.log

# Multiple files, top 20 items, time window, and write to file
python .\log_analyzer.py .\*.log.gz --top 20 --since 2025-12-01 --until 2025-12-11 --output .\output\report.txt

# Read from stdin (e.g., piping a decompressed stream)
Get-Content .\access.log | python .\log_analyzer.py -
```

On Linux/macOS (bash):
```bash
./log_analyzer.py access.log
./log_analyzer.py *.log.gz --top 20 --since 2025-12-01 --until 2025-12-11 --output output/report.txt
zcat access.log.gz | ./log_analyzer.py -
```

## Input Format
Expects the Apache/Nginx "combined" log format, for example:
```
127.0.0.1 - - [10/Oct/2000:13:55:36 -0700] "GET /index.html HTTP/1.0" 200 2326 "http://example.com/start.html" "Mozilla/4.08 [en] (Win98; I ;Nav)"
```
- Parses `ip`, `time`, `request` (method, path, protocol), `status`, `size`, optional `referer`, and `agent`.

## Options
- `files`: One or more log files. Use `-` to read from stdin. `.gz` files supported.
- `--top N`: How many top items to show (default 10).
- `--since VALUE`: Include only logs from this date/time.
  - Accepts `YYYY-MM-DD`, `YYYY-MM-DDTHH:MM:SS`, or `YYYY-MM-DDTHH:MM:SS±HHMM`.
- `--until VALUE`: Include only logs up to this date/time.
  - Same accepted formats as `--since`.
- `--output PATH`: Write the textual report to the given file.
- `--no-404-details`: Do not highlight 404 in the status list.

## Output
Printed summary includes:
- Total requests and malformed/unmatched lines
- Status code summary
- Top N URLs, IPs, referrers, and user-agents
- Requests per day
- Requests per hour (top 10 busiest hours)

When `--output` is provided, the same report is written to the specified file and a confirmation message is printed.

## Examples
```powershell
# Analyze today’s logs and show top 5 items
python .\log_analyzer.py .\access.log --top 5

# Analyze a time range in UTC (naive times treated as UTC)
python .\log_analyzer.py .\access.log --since 2025-12-01 --until 2025-12-11

# Combine multiple sources, including gzipped logs
python .\log_analyzer.py .\access.log .\access.log.1.gz --output .\output\report.txt
```

## Notes
- For very large inputs, reading gzipped logs directly can save disk space and I/O.
- Paths are normalized with query strings stripped for URL counting.
- If a line does not match the combined format, it is counted under "Malformed / unmatched lines".
