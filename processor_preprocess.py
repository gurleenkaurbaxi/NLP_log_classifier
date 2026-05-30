import re

def preprocess_log(raw_log: str) -> str:
    log = raw_log.strip()

    # ── ModernHR: pipe-delimited format ──────────────────────────────────────
    # "TIMESTAMP | LEVEL | HOSTNAME | MESSAGE | key=val | key=val"
    # Split on pipes, drop first 3 fields (timestamp/level/host), keep message,
    # drop trailing key=val fields.
    if log.count("|") >= 3:
        parts = [p.strip() for p in log.split("|")]
        # Find the first part that looks like a real log message (not key=val, not level, not host)
        msg_parts = []
        for p in parts[3:]:
            if not p or re.fullmatch(r'[\w]+=\S+(?:\s+[\w]+=\S+)*', p):
                break
            msg_parts.append(p)
        if msg_parts:
            return " ".join(msg_parts).strip()

    # ── Timestamps ────────────────────────────────────────────────────────────
    # [2025-11-01 14:23:45.456,789] or 2025-11-01T14:23:45.789Z
    log = re.sub(r'\[?\d{4}[-/]\d{2}[-/]\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:[.,]\d+)*Z?\]?', '', log)
    # Syslog: Nov 01 2025 14:23:45
    log = re.sub(
        r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2}\s+\d{4}\s+\d{2}:\d{2}:\d{2}',
        '', log, flags=re.IGNORECASE
    )

    # ── Log levels ────────────────────────────────────────────────────────────
    log = re.sub(
        r'\[\s*(?:ERROR|WARN(?:ING)?|INFO\s*|DEBUG|CRITICAL|FATAL|TRACE|NOTICE)\s*\]',
        '', log, flags=re.IGNORECASE
    )
    log = re.sub(
        r'\b(?:ERROR|WARN(?:ING)?|INFO|DEBUG|CRITICAL|FATAL|TRACE|NOTICE)\b\s*:?',
        '', log, flags=re.IGNORECASE
    )

    # ── Java / Python dotted class names ─────────────────────────────────────
    # [LegacyCRM.WorkflowEngine.OrderProcessor]
    log = re.sub(r'\[[A-Za-z][\w]*(?:\.[A-Za-z][\w]*){1,}\]', '', log)
    # com.billing.service.UserService -
    log = re.sub(r'[A-Za-z][\w]*(?:\.[A-Za-z][\w]*){2,}\s*[-–]\s*', '', log)

    # ── Host / worker identifiers ─────────────────────────────────────────────
    log = re.sub(r'\[[\w][\w-]+-\d+\]', '', log)
    log = re.sub(
        r'\b[\w][\w-]*-(?:prod|dev|stg|worker|gw|api|srv|node|server|gateway)-?\d*\b\s*[-–|]?\s*',
        '', log, flags=re.IGNORECASE
    )

    # ── Thread / PID brackets ─────────────────────────────────────────────────
    log = re.sub(r'\[(?:Thread|PID|TID|pid|tid|main)[-\s:]*[\w-]+\]', '', log, flags=re.IGNORECASE)
    log = re.sub(r'\[http-nio-\d+-exec-\d+\]', '', log)
    # Module[PID]:
    log = re.sub(r'\b\w+\[\d+\]\s*:', '', log)

    # ── Suffix noise ──────────────────────────────────────────────────────────
    # Stack trace: -- at ClassName.method(File.java:342)
    log = re.sub(r'\s+--\s+at\s+.*', '', log)
    # Double-dash metadata: -- rule=RATE_LIMIT threshold=100/min
    log = re.sub(r'\s+--\s+.*$', '', log)
    # Trailing bracket metadata: [ip=..., session=..., latency=23ms]
    log = re.sub(r'\s*\[[\w\s=,./\-]+\]\s*$', '', log)
    # Trailing key=value pairs: job_id=abc elapsed=123s status=OK
    log = re.sub(r'(?:\s+\w+=\S+){2,}$', '', log)

    # ── Stray punctuation / whitespace ────────────────────────────────────────
    log = re.sub(r'^[\s\]\[,.\-–|:]+', '', log)
    log = re.sub(r'[\s\]\[,\-–|]+$', '', log)
    log = re.sub(r'\s+', ' ', log).strip()

    return log


if __name__ == "__main__":
    samples = [
        ('BillingSystem',
         '2025-11-01 14:23:45.123 [INFO ] [http-nio-8080-exec-4] com.billing.service.UserService - User User4521 logged in. [ip=10.0.0.1, session=s_abc123, latency=23ms]'),
        ('AnalyticsEngine',
         '[2025-11-01T14:23:45.789Z] [INFO] analytics-worker-02 - analytics.backupservice.BackupService - Backup completed successfully. job_id=job_8821 elapsed=342s status=OK'),
        ('ModernCRM',
         'Nov 01 2025 14:23:45 ModernCRM-prod-01 SecurityModule[4521]: [ERROR] IP 192.168.1.100 blocked due to potential attack -- rule=RATE_LIMIT_EXCEEDED threshold=100/min'),
        ('ModernHR',
         '2025/11/01 14:23:45 | INFO | hr-api-gw-prod-01 | GET /v2/api/employees HTTP/1.1 RCODE  200 len: 1583 time: 0.1878400 | client=10.0.0.5 | ua=Mozilla/5.0 | req_id=req-abc123'),
        ('LegacyCRM',
         '[2025-11-01 14:23:45.456,789] [ERROR] [LegacyCRM.WorkflowEngine.OrderProcessor] [Thread-12] Case escalation for ticket ID 7324 failed because the assigned support agent is no longer active. -- at OrderProcessor.process(OrderProcessor.java:342)'),
    ]
    for src, s in samples:
        cleaned = preprocess_log(s)
        print(f"[{src}]")
        print(f"  RAW  : {s}")
        print(f"  CLEAN: {cleaned}")
        print()
