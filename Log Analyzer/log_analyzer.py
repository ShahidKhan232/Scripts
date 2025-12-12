#!/usr/bin/env python3
"""
log_analyzer.py

Analyze web server logs (Apache/Nginx combined log format).

Features:
 - Count total requests
 - Count requests by HTTP status (e.g., 404)
 - Top requested pages (URL path)
 - Top client IPs
 - Top referrers
 - Top user-agents
 - Requests per day and per hour (time series summary)
 - Optionally show N top items, handle multiple files and gzipped logs.

Usage:
    ./log_analyzer.py access.log
    ./log_analyzer.py *.log.gz --top 20 --since 2025-12-01 --until 2025-12-11 --output report.txt

Requirements:
 - Python 3.7+
"""

import re
import sys
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import gzip
import io
from typing import Iterable, Tuple, Optional

# Combined log format regex (host ident authuser [date] "request" status bytes "referer" "agent")
LOG_PATTERN = re.compile(
    r'^(?P<ip>\S+) '                           # IP address
    r'\S+ \S+ '                                # ident, authuser (ignored)
    r'\[(?P<time>[^\]]+)\] '                   # time
    r'"(?P<request>[^"]*)" '                   # request line
    r'(?P<status>\d{3}) '                      # status
    r'(?P<size>\S+)'                           # size in bytes or '-'
    r'(?: "(?P<referer>[^"]*)" "(?P<agent>[^"]*)")?'  # optional referer and agent
    r'.*'
)

TIME_FORMAT = "%d/%b/%Y:%H:%M:%S %z"  # e.g., 10/Oct/2000:13:55:36 -0700

def open_maybe_gz(path: str):
    if path == "-":
        return sys.stdin.buffer
    if path.endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8", errors="replace")
    return open(path, "r", encoding="utf-8", errors="replace")

def iter_lines(paths: Iterable[str]):
    for p in paths:
        with open_maybe_gz(p) as fh:
            if p == "-":
                # sys.stdin.buffer is bytes; wrap to text
                stream = io.TextIOWrapper(fh, encoding="utf-8", errors="replace") if isinstance(fh, (bytes, bytearray)) else fh
            else:
                stream = fh
            for line in stream:
                yield line.rstrip("\n")

def parse_line(line: str) -> Optional[dict]:
    m = LOG_PATTERN.match(line)
    if not m:
        return None
    gd = m.groupdict()
    # parse time
    try:
        ts = datetime.strptime(gd["time"], TIME_FORMAT)
    except Exception:
        ts = None
    # parse request -> method, path, protocol
    method, path, proto = ("", "", "")
    if gd.get("request"):
        parts = gd["request"].split()
        if len(parts) >= 1:
            method = parts[0]
        if len(parts) >= 2:
            path = parts[1]
        if len(parts) >= 3:
            proto = parts[2]
    return {
        "ip": gd.get("ip"),
        "time": ts,
        "method": method,
        "path": path,
        "status": int(gd.get("status")) if gd.get("status") else None,
        "size": 0 if (gd.get("size") in (None, "-")) else int(gd.get("size")),
        "referer": gd.get("referer") or "-",
        "agent": gd.get("agent") or "-",
        "raw": line
    }

def normalize_path(path: str, strip_query: bool = True):
    if not path:
        return "-"
    if strip_query:
        return path.split("?", 1)[0]
    return path

def generate_report(files: Iterable[str], top_n: int = 10, start: Optional[datetime] = None, end: Optional[datetime] = None):
    total = 0
    status_counter = Counter()
    url_counter = Counter()
    ip_counter = Counter()
    ref_counter = Counter()
    ua_counter = Counter()
    per_day = Counter()
    per_hour = Counter()
    bad_lines = 0

    for line in iter_lines(files):
        parsed = parse_line(line)
        if parsed is None:
            bad_lines += 1
            continue

        # time filtering
        ts = parsed["time"]
        if ts and start and ts < start:
            continue
        if ts and end and ts > end:
            continue

        total += 1
        status_counter[parsed["status"]] += 1
        p = normalize_path(parsed["path"], strip_query=True)
        url_counter[p] += 1
        ip_counter[parsed["ip"]] += 1
        if parsed["referer"] and parsed["referer"] != "-":
            ref_counter[parsed["referer"]] += 1
        if parsed["agent"] and parsed["agent"] != "-":
            ua_counter[parsed["agent"]] += 1
        if ts:
            per_day[ts.date().isoformat()] += 1
            per_hour[ts.strftime("%Y-%m-%d %H:00")] += 1

    # Build report dictionary
    report = {
        "total_requests": total,
        "bad_lines": bad_lines,
        "status_counts": status_counter,
        "top_urls": url_counter.most_common(top_n),
        "top_ips": ip_counter.most_common(top_n),
        "top_referers": ref_counter.most_common(top_n),
        "top_user_agents": ua_counter.most_common(top_n),
        "per_day": sorted(per_day.items()),
        "per_hour": sorted(per_hour.items()),
    }
    return report

def print_report(report: dict, top_n: int = 10, show_404_details: bool = True):
    print("="*60)
    print("Web Log Analysis Report")
    print("="*60)
    print(f"Total requests analyzed: {report['total_requests']}")
    print(f"Malformed / unmatched lines: {report['bad_lines']}")
    print()
    print("Status code summary:")
    for status, cnt in report["status_counts"].most_common():
        note = ""
        if status == 404 and show_404_details:
            note = "  <-- Not Found (404)"
        print(f"  {status}: {cnt}")
    print()
    print(f"Top {top_n} requested URLs (path, query stripped):")
    for url, cnt in report["top_urls"]:
        print(f"  {cnt:8d}  {url}")
    print()
    print(f"Top {top_n} client IP addresses:")
    for ip, cnt in report["top_ips"]:
        print(f"  {cnt:8d}  {ip}")
    print()
    print(f"Top {top_n} referers:")
    for ref, cnt in report["top_referers"]:
        print(f"  {cnt:8d}  {ref}")
    print()
    print(f"Top {top_n} user-agents:")
    for ua, cnt in report["top_user_agents"]:
        print(f"  {cnt:8d}  {ua[:200]}")  # truncate UA for readability
    print()
    print("Requests per day (date, count):")
    for day, cnt in report["per_day"]:
        print(f"  {day}: {cnt}")
    print()
    print("Requests per hour (YYYY-MM-DD HH:00, count) — top 10 busiest hours:")
    for hour, cnt in sorted(report["per_hour"], key=lambda x: -x[1])[:10]:
        print(f"  {hour}: {cnt}")
    print("="*60)

def parse_args():
    p = argparse.ArgumentParser(description="Analyze Apache/Nginx combined log files and summarize common patterns.")
    p.add_argument("files", nargs="+", help="Log file(s) to analyze. Use '-' for stdin. .gz files are supported.")
    p.add_argument("--top", type=int, default=10, help="How many top items to display for lists (default 10).")
    p.add_argument("--since", type=str, help="Include only logs from this date/time (ISO 8601 or YYYY-MM-DD).")
    p.add_argument("--until", type=str, help="Include only logs up to this date/time (ISO 8601 or YYYY-MM-DD).")
    p.add_argument("--output", type=str, help="Optional file path to write the textual report to.")
    p.add_argument("--no-404-details", action="store_true", help="Don't mark 404 specially in status list.")
    return p.parse_args()

def parse_time_filter(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    # Try ISO formats and fallback to date-only
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            if fmt.endswith("%z"):
                return datetime.strptime(s, fmt)
            else:
                # naive -> interpret as local time with no tz info
                dt = datetime.strptime(s, fmt)
                return dt.replace(tzinfo=timezone.utc)
        except Exception:
            continue
    raise ValueError(f"Could not parse date/time: {s}")

def main():
    args = parse_args()
    try:
        since = parse_time_filter(args.since) if args.since else None
        until = parse_time_filter(args.until) if args.until else None
    except ValueError as e:
        print("Error parsing date/time filters:", e, file=sys.stderr)
        sys.exit(2)

    report = generate_report(args.files, top_n=args.top, start=since, end=until)
    # Capture output optionally to file
    if args.output:
        with open(args.output, "w", encoding="utf-8") as out:
            # temporarily redirect print to file by building string
            from io import StringIO
            buf = StringIO()
            # monkeypatch print target
            old_stdout = sys.stdout
            sys.stdout = buf
            print_report(report, top_n=args.top, show_404_details=not args.no_404_details)
            sys.stdout = old_stdout
            out.write(buf.getvalue())
        print(f"Report written to {args.output}")
    else:
        print_report(report, top_n=args.top, show_404_details=not args.no_404_details)

if __name__ == "__main__":
    main()
