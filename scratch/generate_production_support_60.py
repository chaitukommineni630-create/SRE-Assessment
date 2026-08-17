import json
import os

questions = []
id_counter = 1

def add_mcq(q, options, ans):
    global id_counter
    questions.append({
        "id": id_counter,
        "type": "mcq",
        "question": q,
        "options": options,
        "answer": ans,
        "weight": 1
    })
    id_counter += 1

def add_text_question(type_val, q, keywords, sample_snippet=None):
    global id_counter
    item = {
        "id": id_counter,
        "type": type_val,
        "question": q,
        "expected_keywords": keywords,
        "min_keyword_matches": 1,
        "weight": 2
    }
    if sample_snippet:
        item["sample_snippet"] = sample_snippet
    questions.append(item)
    id_counter += 1

# --- 15 x Scenario-based Incident Triage Questions ---
scenarios = [
    (
        "INCIDENT TRIAGE: A critical web service is returning HTTP 504 Gateway Timeouts. CPU usage on database node is 100%. What are your exact triage and resolution steps?",
        ["slow query", "lock", "thread dump", "connection pool", "top", "restart", "index"],
        "[2026-08-17 20:00:01] ERROR ConnectionPoolTimeout: All 100 connections acquired in 30000ms.\n[2026-08-17 20:00:02] WARN DBQuery: 'SELECT * FROM orders WHERE status = 'PENDING' FOR UPDATE' execution time: 42.1s"
    ),
    (
        "INCIDENT TRIAGE: OutOfMemoryError: Java heap space is causing microservice restarts every 10 minutes. How do you isolate the leak using production diagnostics?",
        ["jmap", "heap dump", "gc log", "mat", "memory leak", "heap", "thread dump"],
        "java.lang.OutOfMemoryError: Java heap space\n    at java.util.Arrays.copyOf(Arrays.java:3332)\n    at java.lang.AbstractStringBuilder.ensureCapacityInternal(AbstractStringBuilder.java:124)"
    ),
    (
        "INCIDENT TRIAGE: Disk partition /var/log reached 99% capacity on a Linux worker node causing API failures. Describe your step-by-step emergency cleanup and preventive policy.",
        ["df -h", "du -sh", "logrotate", "truncate", "journalctl", "compress", "rm"],
        "Filesystem      Size  Used Avail Use% Mounted on\n/dev/sda1        50G   49.5G  0.5G  99% /var/log"
    ),
    (
        "INCIDENT TRIAGE: An SSL/TLS certificate expired on your main API gateway endpoint. Outline the immediate rollback/replacement steps and long-term automated monitoring solution.",
        ["certbot", "openssl", "acme", "nginx -s reload", "tls", "expire", "cron"],
        "curl: (60) SSL certificate problem: certificate has expired\nExpire Date: 2026-08-17 19:00:00 UTC"
    ),
    (
        "INCIDENT TRIAGE: High rate of HTTP 500 errors occurring only after a deployment of v2.4.1. Rollback script fails due to database migration locks. How do you recover service?",
        ["rollback", "feature flag", "drain traffic", "migration", "database lock", "canary", "revert"],
        "[ERROR] Migration V2_4__add_index failed: Lock wait timeout exceeded; try restarting transaction."
    ),
    (
        "INCIDENT TRIAGE: Cascading failure across 3 microservices due to queue backup in Kafka. How do you apply circuit breakers and rate limiting to restore balance?",
        ["circuit breaker", "rate limit", "backpressure", "consumer group", "lag", "kafka", "resilience4j"],
        "[WARN] KafkaConsumer: Lag increased to 450,000 messages on topic orders-events."
    ),
    (
        "INCIDENT TRIAGE: DNS resolution failure across cluster nodes preventing microservices from talking to internal host api.internal.company.com. What troubleshooting tools and fixes do you apply?",
        ["nslookup", "dig", "resolv.conf", "coredns", "dns", "hosts", "cache"],
        "curl: (6) Could not resolve host: api.internal.company.com"
    ),
    (
        "INCIDENT TRIAGE: High latency spike on Redis cache cluster causing database overload. What metrics and commands do you execute to identify cache stampede or key eviction?",
        ["redis-cli", "info memory", "slowlog", "eviction", "ttl", "hit ratio", "cache stampede"],
        "[REDIS] maxmemory reached. 10,000 keys evicted per second. Hit ratio dropped to 12%."
    ),
    (
        "INCIDENT TRIAGE: Kubernetes pod stays in CrashLoopBackOff with code 137. Explain what code 137 means and how you troubleshoot and resolve it.",
        ["oomkilled", "memory limit", "kubectl logs", "kubectl describe", "resources", "limits", "exit code 137"],
        "State: Waiting / Reason: CrashLoopBackOff / Last State: Terminated / Exit Code: 137"
    ),
    (
        "INCIDENT TRIAGE: Intermittent connection reset by peer errors between Nginx reverse proxy and upstream Node.js app servers. How do you inspect keepalive settings and TCP sockets?",
        ["keepalive", "tcp", "netstat", "ss", "nginx", "proxy_pass", "socket"],
        "[error] 104: Connection reset by peer while reading response header from upstream server"
    ),
    (
        "INCIDENT TRIAGE: A Sev-1 incident was triggered because payment processing stopped working. Describe your immediate communication protocol with stakeholders.",
        ["bridge", "statuspage", "incident commander", "stakeholders", "sev-1", "cadence", "timeline"],
        "Alert: PaymentGatewayErrorRate > 15% for 5 consecutive minutes."
    ),
    (
        "INCIDENT TRIAGE: Network packet loss between primary and secondary datacenter causing replication lag. What diagnostic commands do you run?",
        ["mtr", "traceroute", "ping", "iperf", "tcpdump", "packet loss", "latency"],
        "Ping statistics: 45 packets transmitted, 32 received, 28.8% packet loss."
    ),
    (
        "INCIDENT TRIAGE: Third-party API vendor degrades to 5 second response times. How do you decouple your synchronous dependency to maintain SLA?",
        ["async", "queue", "fallback", "timeout", "circuit breaker", "retry", "graceful degradation"],
        "[HTTP] GET https://api.vendor.com/v1/verify timeout after 5000ms."
    ),
    (
        "INCIDENT TRIAGE: Security scanner flags an active log injection vulnerability in production logs. How do you sanitize application logging output?",
        ["sanitize", "log injection", "encoder", "escape", "logger", "input validation"],
        "Log entry contains unescaped newline: User logged in: admin\\n[CRITICAL] System overridden"
    ),
    (
        "INCIDENT TRIAGE: Post-Incident Review (PIR) preparation: What 5 core components must be present in a blameless post-mortem report?",
        ["timeline", "root cause", "blameless", "action items", "impact", "detection", "mitigation"],
        "Incident Retrospective Document Draft"
    )
]

for q, kw, snip in scenarios:
    add_text_question("scenario", q, kw, snip)


# --- 10 x Python Coding Exercises ---
coding_qs = [
    (
        "PYTHON CODING: Write a Python function `parse_error_logs(file_path)` that opens a log file, reads line-by-line, and returns a dictionary counting occurrences of HTTP status codes (e.g. 200, 404, 500).",
        ["def parse_error_logs", "with open", "readline", "dict", "re.findall", "split", "count"],
        "Example log: '127.0.0.1 - [17/Aug/2026] \"GET /api/v1/resource HTTP/1.1\" 500 1432'"
    ),
    (
        "PYTHON CODING: Write a Python script to send an HTTP GET request to `http://localhost:5000/health` with a 3-second timeout and print 'HEALTHY' if status code is 200, else 'UNHEALTHY'.",
        ["import requests", "requests.get", "timeout=3", "status_code == 200", "try", "except"],
        "Health check endpoint monitoring"
    ),
    (
        "PYTHON CODING: Write a Python function `check_disk_usage(threshold_percent)` using `shutil.disk_usage` that returns True if used space percentage exceeds threshold.",
        ["import shutil", "shutil.disk_usage", "total", "used", "free", "percentage"],
        "Automated disk alert utility"
    ),
    (
        "PYTHON CODING: Write a Python function using `subprocess.run` to execute the Linux `df -h` command safely and return the stdout as a string.",
        ["import subprocess", "subprocess.run", "capture_output=True", "text=True", "stdout"],
        "Executing OS diagnostic commands"
    ),
    (
        "PYTHON CODING: Write a Python script to parse a 1GB JSON log file line-by-line using streaming to prevent `MemoryError`.",
        ["import json", "with open", "for line in", "json.loads", "yield"],
        "Large dataset memory streaming"
    ),
    (
        "PYTHON CODING: Write a Python regular expression pattern and code using `re.search` to extract an IPv4 address from a log line.",
        ["import re", "re.search", "r'\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}\\.\\d{1,3}'", "group"],
        "Log line: 'Connection refused from IP 192.168.1.105 on port 8080'"
    ),
    (
        "PYTHON CODING: Write a Python script to archive all `.log` files in `/tmp/logs/` into a timestamped `.tar.gz` archive using `tarfile` module.",
        ["import tarfile", "tarfile.open", "w:gz", "add", "os.listdir"],
        "Log retention archiver"
    ),
    (
        "PYTHON CODING: Write a Python function `tail_file(filename, n=10)` to read and return the last `n` lines of a file efficiently.",
        ["def tail_file", "with open", "readlines", "[-n:]", "deque"],
        "Emulating Linux tail utility"
    ),
    (
        "PYTHON CODING: Write a Python context manager or `try...finally` block that acquires a lock file and guarantees its deletion even if an exception occurs.",
        ["try", "finally", "os.remove", "os.path.exists", "lock"],
        "Process synchronization guard"
    ),
    (
        "PYTHON CODING: Write a Python function to aggregate slow DB query durations from a list of log entries and return the average query duration.",
        ["sum", "len", "average", "float", "duration", "parse"],
        "Performance metric aggregator"
    )
]

for q, kw, snip in coding_qs:
    add_text_question("coding", q, kw, snip)


# --- 10 x Splunk Query Writing ---
splunk_qs = [
    (
        "SPLUNK QUERY: Write a Splunk search query to find all log events containing 'ERROR' or 'CRITICAL' in index `app_logs` for the last 1 hour.",
        ["index=app_logs", "ERROR", "CRITICAL", "earliest=-1h"],
        "Splunk search syntax"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query to calculate the top 10 IP addresses generating HTTP 500 errors.",
        ["index=", "status=500", "top", "limit=10", "clientip"],
        "Top error producers aggregation"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query to compute the average and 95th percentile (`perc95`) of response times grouped by URI path.",
        ["stats", "avg(response_time)", "perc95(response_time)", "by", "uri_path"],
        "Latency distribution analysis"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query using `rex` to extract a field named `transaction_id` from a log message string.",
        ["rex", "field=_raw", "transaction_id", "(?<transaction_id>"],
        "Regex field extraction syntax"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query using `transaction` command to group logs by `session_id` and calculate total transaction duration.",
        ["transaction", "session_id", "maxspan", "duration"],
        "Session transaction tracking"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query using `timechart` to plot the hourly count of log events by severity level over the past 24 hours.",
        ["timechart", "span=1h", "count", "by", "severity", "earliest=-24h"],
        "Timechart visualization query"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query to filter out internal IP addresses (`10.0.*`) and display only external request counts.",
        ["NOT", "clientip=10.0.*", "stats", "count"],
        "Excluding internal traffic"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query using `eval` to create a new field `is_slow` that marks requests taking > 2000ms as 'Yes', else 'No'.",
        ["eval", "is_slow", "if", "response_time > 2000"],
        "Conditional field creation"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query to alert when the count of failed login attempts for any user exceeds 5 within 5 minutes.",
        ["index=auth", "action=failure", "stats", "count", "by", "user", "where count > 5"],
        "Security brute-force detector"
    ),
    (
        "SPLUNK QUERY: Write a Splunk query to lookup hostname details from a CSV lookup file `host_inventory.csv` based on `host` field.",
        ["lookup", "host_inventory.csv", "host", "OUTPUT"],
        "Splunk lookup enrichment"
    )
]

for q, kw, snip in splunk_qs:
    add_text_question("splunk", q, kw, snip)


# --- 10 x GenAI Prompting & Operations ---
genai_qs = [
    (
        "GENAI PROMPTING: Write an effective prompt to ask an LLM to generate a comprehensive Post-Incident Review (PIR) template for a Sev-1 Outage.",
        ["post-incident review", "pir", "root cause", "timeline", "action items", "sev-1", "mitigation"],
        "Incident post-mortem automation prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt for an AI assistant to analyze a 100-line Java stack trace and pinpoint the root cause line and exception type.",
        ["stack trace", "root cause", "exception", "line number", "explain", "fix"],
        "Stacktrace analyzer prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt asking AI to refactor a monolithic Python script into clean, modular functions following PEP8 standards.",
        ["refactor", "modular", "pep8", "functions", "clean code", "python"],
        "Code refactoring prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt to instruct an AI to create a Kubernetes Deployment YAML manifest with CPU memory limits and readiness probes.",
        ["kubernetes", "deployment", "yaml", "resources", "limits", "readinessProbe", "livenessProbe"],
        "Infrastructure manifest generator prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt to ask AI to explain a complex Splunk query line-by-line for junior support engineers.",
        ["explain line by line", "splunk", "query", "breakdown", "junior"],
        "Query explanation prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt to instruct AI to generate a synthetic dataset of 20 HTTP access logs containing 5 anomalies.",
        ["synthetic", "logs", "access log", "anomalies", "http status"],
        "Log generation prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt for AI to draft a clear, empathetic customer outage status update email during an active Sev-1 incident.",
        ["status update", "customer", "empathetic", "outage", "timeline", "investigating"],
        "Customer communication prompt"
    ),
    (
        "GENAI PROMPTING: How do you prompt an AI to create a step-by-step troubleshooting runbook for a Cassandra database cluster node failure?",
        ["runbook", "cassandra", "node failure", "nodetool", "troubleshooting"],
        "Runbook creation prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt to convert a legacy Shell script into an equivalent Ansible playbook task.",
        ["convert", "bash script", "ansible playbook", "idempotent", "tasks"],
        "Script to IAC conversion prompt"
    ),
    (
        "GENAI PROMPTING: Write a prompt to ask AI to review a Terraform HCL script for security vulnerabilities and exposed API keys.",
        ["terraform", "security audit", "vulnerabilities", "exposed secrets", "hcl"],
        "Infrastructure security audit prompt"
    )
]

for q, kw, snip in genai_qs:
    add_text_question("genai_prompt", q, kw, snip)


# --- 15 x SRE & DevOps MCQs ---
mcqs = [
    ("What does MTTR stand for in Production Support?", ["Mean Time To Recover", "Maximum Time To Repair", "Minimum Time To Respond", "Mean Time To Release"], "Mean Time To Recover"),
    ("Which HTTP status code represents 'Internal Server Error'?", ["200", "404", "500", "503"], "500"),
    ("What is the main role of a Load Balancer in high-availability web applications?", ["Encrypt database fields", "Distribute incoming traffic across multiple app instances", "Execute background batch jobs", "Compile source code"], "Distribute incoming traffic across multiple app instances"),
    ("In Linux, which command shows real-time process resource usage (CPU/Memory)?", ["ls", "top", "chmod", "grep"], "top"),
    ("What port does SSH protocol typically run on?", ["21", "22", "80", "443"], "22"),
    ("What is a primary symptom of a Memory Leak in a Java microservice?", ["Decreasing CPU utilization", "Frequent OutOfMemoryError exceptions over time", "Faster response times", "Reduced log output"], "Frequent OutOfMemoryError exceptions over time"),
    ("Which Linux command checks basic IP network connectivity between two servers?", ["ping", "cat", "echo", "chmod"], "ping"),
    ("What indicates database lock contention in production?", ["Queries executing instantly", "High system throughput", "Database queries timing out or blocking active connections", "Zero disk I/O"], "Database queries timing out or blocking active connections"),
    ("What does the Linux permission mode 'chmod 777' represent?", ["Full read, write, and execute permissions for Owner, Group, and Others", "Read-only access", "No access", "Owner-only access"], "Full read, write, and execute permissions for Owner, Group, and Others"),
    ("Which file in Linux contains standard system logs?", ["/var/log/syslog or /var/log/messages", "/tmp/app.log", "/etc/passwd", "/dev/null"], "/var/log/syslog or /var/log/messages"),
    ("What does CI/CD stand for?", ["Continuous Integration / Continuous Deployment", "Code Inspection / Code Delivery", "Centralized Integration / Central Deployment", "Control Iteration / Control Design"], "Continuous Integration / Continuous Deployment"),
    ("What is the core objective of Production Support Engineering?", ["Build front-end mockups", "Ensure system stability, uptime, and rapid incident resolution", "Design sales presentations", "Conduct financial audits"], "Ensure system stability, uptime, and rapid incident resolution"),
    ("Which command searches for specific string patterns inside files in Linux?", ["find", "grep", "tar", "zip"], "grep"),
    ("What is Docker primarily used for?", ["Containerizing applications with their dependencies", "Managing database schemas", "Network hardware routing", "Video encoding"], "Containerizing applications with their dependencies"),
    ("Which of the following is a widely used Application Performance Monitoring (APM) tool?", ["AppDynamics / Datadog / Dynatrace", "Microsoft Excel", "Photoshop", "Notepad++"], "AppDynamics / Datadog / Dynatrace")
]

for q, opts, ans in mcqs:
    add_mcq(q, opts, ans)


output_path = r"c:\Users\Lenovo\SRE-Assessment\question_sets\production_support.json"
os.makedirs(os.path.dirname(output_path), exist_ok=True)
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(questions, f, indent=2)

print(f"Successfully generated {len(questions)} comprehensive Production Support questions in {output_path}")
