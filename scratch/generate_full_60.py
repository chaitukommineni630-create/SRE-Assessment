import json, os

Q = []
_id = 0

def mcq(question, difficulty, options, answer):
    global _id; _id += 1
    Q.append({"id": _id, "type": "mcq", "question": question, "difficulty": difficulty, "options": options, "answer": answer, "weight": 1})

def scenario(question, difficulty, keywords, snippet=None):
    global _id; _id += 1
    item = {"id": _id, "type": "scenario", "question": question, "difficulty": difficulty, "expected_keywords": keywords, "min_keyword_matches": 1, "weight": 2}
    if snippet: item["sample_snippet"] = snippet
    Q.append(item)

def coding(question, difficulty, keywords, snippet=None):
    global _id; _id += 1
    item = {"id": _id, "type": "coding", "question": question, "difficulty": difficulty, "expected_keywords": keywords, "min_keyword_matches": 1, "weight": 2}
    if snippet: item["sample_snippet"] = snippet
    Q.append(item)

def splunk(question, difficulty, keywords, snippet=None):
    global _id; _id += 1
    item = {"id": _id, "type": "splunk", "question": question, "difficulty": difficulty, "expected_keywords": keywords, "min_keyword_matches": 1, "weight": 2}
    if snippet: item["sample_snippet"] = snippet
    Q.append(item)

def genai(question, difficulty, keywords):
    global _id; _id += 1
    Q.append({"id": _id, "type": "genai_prompt", "question": question, "difficulty": difficulty, "expected_keywords": keywords, "min_keyword_matches": 1, "weight": 2})

# =========================================================================
# SECTION 1: ITSM & Process Management (5 questions)
# =========================================================================
mcq("What is the primary goal of ITIL Incident Management?",
    "associate",
    ["Restore normal service operation as quickly as possible",
     "Find the root cause of recurring failures",
     "Approve change requests",
     "Train new employees"],
    "Restore normal service operation as quickly as possible")

mcq("In ITSM, what is the difference between a Known Error and a Problem?",
    "senior",
    ["A Known Error has an identified root cause and documented workaround; a Problem is still under investigation",
     "They are the same thing",
     "A Known Error is a hardware failure; a Problem is a software bug",
     "A Problem has been fixed; a Known Error has not"],
    "A Known Error has an identified root cause and documented workaround; a Problem is still under investigation")

mcq("What does SLA stand for in production support?",
    "associate",
    ["Service Level Agreement", "System Load Average", "Software Licensing Authority", "Server Log Archive"],
    "Service Level Agreement")

scenario("A Sev-1 outage occurs after an unauthorized emergency change was deployed during peak hours. Describe your incident commander workflow, escalation path, and post-incident CAB review process.",
    "senior",
    ["incident commander", "escalation", "cab", "change advisory", "rollback", "post-mortem", "sla"],
    "[ALERT] Unauthorized change ID CHG-9912 deployed at 14:30 UTC. Payment gateway returning HTTP 503.")

mcq("What is the purpose of a Post-Incident Review (PIR)?",
    "associate",
    ["To identify root cause and create preventive action items in a blameless culture",
     "To penalize the on-call engineer",
     "To delete server logs",
     "To delay customer notifications"],
    "To identify root cause and create preventive action items in a blameless culture")

# =========================================================================
# SECTION 2: Large Scale Architecture & Middleware (7 questions)
# =========================================================================
mcq("What is the primary role of an API Gateway in a microservices architecture?",
    "associate",
    ["Routing, authentication, rate limiting, and request transformation",
     "Executing SQL queries directly",
     "Compiling Java source code",
     "Storing user session cookies"],
    "Routing, authentication, rate limiting, and request transformation")

mcq("Which middleware platform provides asynchronous event streaming between microservices?",
    "associate",
    ["Apache Kafka / RabbitMQ", "MySQL Database", "Nginx Web Server", "Docker Container"],
    "Apache Kafka / RabbitMQ")

scenario("Your multi-datacenter deployment uses Kafka for order event streaming. Consumer group lag has reached 500K messages on topic 'orders-v2'. Diagnose whether the issue is consumer throughput or broker partition bottleneck.",
    "senior",
    ["kafka", "consumer lag", "partition", "offset", "rebalance", "broker", "throughput"],
    "kafka-consumer-groups --describe --group order-svc\nGROUP       TOPIC       PARTITION  CURRENT-OFFSET  LOG-END-OFFSET  LAG\norder-svc   orders-v2   0          1200000         1700000         500000")

scenario("Compare Monolithic vs Microservices architecture from a production support and blast radius perspective during a high-traffic event.",
    "associate",
    ["blast radius", "monolith", "microservices", "scaling", "isolation", "decoupled", "fault tolerance"])

mcq("In an active-active multi-datacenter setup, what mechanism prevents split-brain scenarios during WAN partition?",
    "senior",
    ["Quorum consensus protocol (e.g. Raft / Paxos)",
     "Increasing CPU on all nodes",
     "Restarting the load balancer",
     "Disabling DNS completely"],
    "Quorum consensus protocol (e.g. Raft / Paxos)")

mcq("What does a Load Balancer primarily do in a high-availability web architecture?",
    "associate",
    ["Distributes incoming traffic across multiple application instances",
     "Encrypts database columns",
     "Compiles Java code",
     "Executes background cron jobs"],
    "Distributes incoming traffic across multiple application instances")

mcq("What is the Circuit Breaker pattern in microservices?",
    "associate",
    ["A resilience pattern that fails fast when an upstream service is down to prevent cascading failures",
     "A physical fuse in the server room",
     "A script that formats JSON files",
     "A type of database index"],
    "A resilience pattern that fails fast when an upstream service is down to prevent cascading failures")

# =========================================================================
# SECTION 3: Infrastructure Troubleshooting (6 questions)
# =========================================================================
scenario("Linux server load average is 32 on an 8-core CPU. The 'top' command shows 94% I/O wait (%wa). What commands do you run to pinpoint the disk bottleneck process?",
    "associate",
    ["iotop", "iostat", "top", "wa", "disk", "pidstat", "strace"],
    "top - 20:30:00 up 45 days, load average: 32.10, 28.40, 22.15\n%Cpu(s):  2.1 us,  1.5 sy,  0.0 ni,  2.4 id, 94.0 wa,  0.0 hi")

mcq("Which Linux command displays available free memory in megabytes?",
    "associate",
    ["free -m", "ls -lh", "pwd", "cat /etc/hosts"],
    "free -m")

mcq("In Linux, which command shows real-time process resource usage?",
    "associate",
    ["top / htop", "chmod", "grep", "tar"],
    "top / htop")

scenario("A Java application is consuming 98% RAM and crashing with 'java.lang.OutOfMemoryError: Metaspace'. How do you collect heap diagnostics before the container is killed?",
    "senior",
    ["jmap", "jcmd", "heap dump", "metaspace", "classloader", "gc log", "memory leak"],
    "java.lang.OutOfMemoryError: Metaspace\n  at java.lang.ClassLoader.defineClass1(Native Method)")

mcq("What does Linux 'chmod 755' grant?",
    "associate",
    ["Owner: read/write/execute; Group and Others: read/execute",
     "No permissions for anyone",
     "Full permissions for everyone",
     "Write-only access for owner"],
    "Owner: read/write/execute; Group and Others: read/execute")

scenario("Disk partition /var/log is at 99% on a production server causing API failures. Walk through your emergency cleanup and long-term prevention plan.",
    "associate",
    ["df -h", "du -sh", "logrotate", "truncate", "journalctl", "compress", "rm"],
    "Filesystem      Size  Used Avail Use% Mounted on\n/dev/sda1        50G   49.5G  0.5G  99% /var/log")

# =========================================================================
# SECTION 4: Network Troubleshooting (5 questions)
# =========================================================================
scenario("Microservice A cannot reach Microservice B at 'api.internal:8080'. Describe your layer-3 to layer-7 network troubleshooting workflow.",
    "associate",
    ["ping", "traceroute", "telnet", "curl", "dns", "dig", "nc", "firewall"],
    "curl: (7) Failed to connect to api.internal port 8080: Connection refused")

mcq("Which tool measures network latency and packet loss along every hop to a destination?",
    "associate",
    ["mtr / traceroute", "chmod", "ls", "grep"],
    "mtr / traceroute")

mcq("What port does HTTPS encrypted traffic run on by default?",
    "associate",
    ["443", "80", "22", "8080"],
    "443")

mcq("What port does SSH run on by default?",
    "associate",
    ["22", "443", "80", "3389"],
    "22")

scenario("Intermittent 28% packet loss between primary and secondary datacenter. Your replication lag is spiking. What diagnostic commands do you run and what remediation steps follow?",
    "senior",
    ["mtr", "traceroute", "ping", "iperf", "tcpdump", "packet loss", "latency", "ISP"],
    "Ping: 45 packets transmitted, 32 received, 28.8% packet loss, time 44003ms")

# =========================================================================
# SECTION 5: Database Troubleshooting (5 questions)
# =========================================================================
mcq("What is the primary cause of database connection pool exhaustion in production?",
    "associate",
    ["Leaked connections that are acquired but never released in application code",
     "Fast query execution",
     "Too much RAM",
     "Low network traffic"],
    "Leaked connections that are acquired but never released in application code")

scenario("PostgreSQL primary database experiences thread pool exhaustion and query deadlocks during peak hours. How do you identify blocking PIDs and resolve the contention?",
    "senior",
    ["pg_stat_activity", "blocking_pid", "kill", "connection pool", "deadlock", "max_connections", "lock wait"],
    "[ERROR] FATAL: remaining connection slots reserved for superusers\nActive connections: 450/500")

mcq("Which database isolation level prevents Phantom Reads but may cause higher serialization failures?",
    "senior",
    ["SERIALIZABLE", "READ COMMITTED", "READ UNCOMMITTED", "REPEATABLE READ"],
    "SERIALIZABLE")

mcq("What is the purpose of a database index?",
    "associate",
    ["To speed up data retrieval queries at the cost of additional storage and write overhead",
     "To encrypt user passwords",
     "To format output text",
     "To delete duplicate rows"],
    "To speed up data retrieval queries at the cost of additional storage and write overhead")

scenario("A slow query 'SELECT * FROM orders WHERE status=PENDING FOR UPDATE' is taking 42 seconds and causing lock escalation. How do you diagnose and optimize?",
    "senior",
    ["explain analyze", "index", "for update", "lock", "slow query log", "query plan"],
    "[SLOW QUERY] 42.1s: SELECT * FROM orders WHERE status='PENDING' FOR UPDATE;\nRows examined: 12,500,000")

# =========================================================================
# SECTION 6: Middleware (Kafka / MQ) (3 questions)
# =========================================================================
mcq("What happens when a Kafka consumer group has fewer consumers than topic partitions?",
    "associate",
    ["Some consumers read from multiple partitions to cover all data",
     "Kafka crashes",
     "Messages are lost permanently",
     "The topic is deleted"],
    "Some consumers read from multiple partitions to cover all data")

scenario("RabbitMQ message queue is backing up with 200K unacknowledged messages. Consumer pods show high CPU. How do you apply backpressure and scale consumers?",
    "senior",
    ["prefetch", "consumer", "scale", "backpressure", "ack", "dead letter", "queue depth"],
    "[RABBITMQ] Queue 'payment-events': 200,000 ready, 15,000 unacked. Consumer utilization: 12%")

mcq("What is a Dead Letter Queue (DLQ) used for?",
    "associate",
    ["To store messages that failed processing after maximum retry attempts for later analysis",
     "To permanently delete messages",
     "To encrypt message payloads",
     "To compress log files"],
    "To store messages that failed processing after maximum retry attempts for later analysis")

# =========================================================================
# SECTION 7: Web Services & HTTP Errors (5 questions)
# =========================================================================
mcq("What does HTTP status code 502 Bad Gateway indicate?",
    "associate",
    ["The proxy/gateway received an invalid response from the upstream server",
     "The request was successful",
     "The client sent a bad request",
     "The resource was moved permanently"],
    "The proxy/gateway received an invalid response from the upstream server")

mcq("What does HTTP 401 Unauthorized signify?",
    "associate",
    ["Authentication credentials are missing or invalid",
     "Server crashed",
     "Resource not found",
     "Request too large"],
    "Authentication credentials are missing or invalid")

scenario("Nginx reverse proxy returns 504 Gateway Timeout but upstream application logs show zero incoming requests. Where is the request being dropped and how do you trace it?",
    "senior",
    ["nginx", "upstream", "firewall", "security group", "timeout", "proxy_pass", "tcpdump"],
    "2026/08/17 [error] upstream timed out (110: Connection timed out) while connecting to upstream, server: api.prod.local")

mcq("What is the difference between HTTP 403 Forbidden and 401 Unauthorized?",
    "associate",
    ["401 means not authenticated; 403 means authenticated but lacks permission",
     "They are the same",
     "403 is a server error; 401 is a client error",
     "401 means page not found; 403 means server crash"],
    "401 means not authenticated; 403 means authenticated but lacks permission")

scenario("Your REST API returns intermittent HTTP 429 Too Many Requests. Design a rate limiting and retry strategy with exponential backoff.",
    "senior",
    ["rate limit", "429", "backoff", "exponential", "retry", "token bucket", "throttle"],
    "HTTP 429 Too Many Requests\nRetry-After: 30\nX-RateLimit-Remaining: 0")

# =========================================================================
# SECTION 8: Batch Processes & Cron Jobs (3 questions)
# =========================================================================
scenario("A nightly cron job processing settlement CSV data failed midway at row 45201 due to corrupt data. How do you design an idempotent re-execution strategy?",
    "associate",
    ["idempotent", "checkpoint", "cron", "validation", "re-run", "bad record", "rollback"],
    "CRON ERROR [02:00:00]: Line 45201 invalid field count: Expected 12, got 10. Process aborted.")

mcq("How do you prevent duplicate concurrent execution of a batch cron job if a prior run is still active?",
    "associate",
    ["Use flock / PID lockfile guard to ensure single instance",
     "Increase server RAM",
     "Delete the cron file",
     "Rename the script each time"],
    "Use flock / PID lockfile guard to ensure single instance")

scenario("An ETL data pipeline job runs every 6 hours but started failing silently. No alerts fired because exit code was 0 despite partial data load. How do you add data completeness validation?",
    "senior",
    ["row count", "checksum", "validation", "assert", "alert", "exit code", "monitoring", "reconciliation"],
    "Pipeline completed: EXIT 0. Rows loaded: 12,000 (Expected: 450,000)")

# =========================================================================
# SECTION 9: SRE & Observability (4 questions)
# =========================================================================
mcq("What is an Error Budget in Site Reliability Engineering?",
    "associate",
    ["The maximum allowable unreliability derived from an SLO (e.g. 99.9% uptime = 43.8 min/month downtime budget)",
     "The money spent on cloud services",
     "The budget for buying developer laptops",
     "The fine paid after an outage"],
    "The maximum allowable unreliability derived from an SLO (e.g. 99.9% uptime = 43.8 min/month downtime budget)")

mcq("Which metrics are the 'Four Golden Signals' of monitoring in SRE?",
    "associate",
    ["Latency, Traffic, Errors, and Saturation",
     "CPU, RAM, Disk, and Network",
     "Cost, Revenue, Users, and Clicks",
     "Builds, Tests, Commits, and Deploys"],
    "Latency, Traffic, Errors, and Saturation")

mcq("Which tool is specifically designed for Application Performance Monitoring (APM)?",
    "associate",
    ["AppDynamics / Datadog / Dynatrace", "Microsoft Notepad", "Git", "Docker"],
    "AppDynamics / Datadog / Dynatrace")

mcq("What does MTTR stand for?",
    "associate",
    ["Mean Time To Recover", "Maximum Time To Repair", "Minimum Time To Respond", "Mean Time To Release"],
    "Mean Time To Recover")

# =========================================================================
# SECTION 10: Cloud & DevOps (4 questions)
# =========================================================================
mcq("What is the key benefit of Blue-Green deployment?",
    "associate",
    ["Zero-downtime deployments and instant rollback by switching traffic between two identical environments",
     "It makes code run faster",
     "It removes the need for testing",
     "It auto-deletes old logs"],
    "Zero-downtime deployments and instant rollback by switching traffic between two identical environments")

mcq("What is Canary Deployment?",
    "senior",
    ["Rolling out changes to a small subset (e.g. 5%) of users before full fleet deployment",
     "Deploying at 5 AM",
     "Deploying without any testing",
     "Replacing all servers simultaneously"],
    "Rolling out changes to a small subset (e.g. 5%) of users before full fleet deployment")

scenario("AWS EKS auto-scaler fails to launch new pods under a sudden 10x traffic burst. How do you diagnose quota limits vs resource starvation?",
    "senior",
    ["hpa", "auto-scale", "quota", "limits", "pending pods", "node capacity", "cpu throttling"],
    "0/12 nodes available: 12 Insufficient memory, 4 Insufficient cpu.")

mcq("What does Git cherry-pick do?",
    "associate",
    ["Applies a specific commit from one branch onto another",
     "Deletes a remote repository",
     "Creates a new Docker container",
     "Installs Python packages"],
    "Applies a specific commit from one branch onto another")

# =========================================================================
# SECTION 11: Python Coding (5 questions)
# =========================================================================
coding("Write a Python function 'parse_error_logs(filepath)' that reads a log file line-by-line and returns a dictionary counting HTTP status codes 200, 404, and 500.",
    "associate",
    ["def parse_error_logs", "with open", "readline", "dict", "count", "500", "404"],
    "192.168.1.10 - [17/Aug/2026] \"GET /api/v1/users HTTP/1.1\" 500 1432")

coding("Write a Python script using subprocess to execute 'df -h', parse stdout, and alert if any mount exceeds 90% disk usage.",
    "senior",
    ["import subprocess", "subprocess.run", "capture_output", "re.search", "> 90", "alert"],
    "Disk usage monitoring automation")

coding("Write a Python function 'tail_file(filename, n=10)' that returns the last n lines of a file efficiently.",
    "associate",
    ["def tail_file", "with open", "readlines", "[-n:]", "return"],
    "Linux tail command emulation in Python")

coding("Write a Python script using 'requests' to send an HTTP GET to 'http://localhost:5000/health' with a 3-second timeout. Print 'HEALTHY' if 200, else 'UNHEALTHY'.",
    "associate",
    ["import requests", "requests.get", "timeout", "status_code", "try", "except"],
    "Application health check monitoring script")

coding("Write a Python function to stream-parse a 1GB JSON log file line-by-line using a generator to avoid MemoryError.",
    "senior",
    ["def", "with open", "for line in", "json.loads", "yield", "generator"],
    "Memory-efficient large file processing")

# =========================================================================
# SECTION 12: Splunk SPL Queries (5 questions)
# =========================================================================
splunk("Write a Splunk query to find all ERROR or CRITICAL events in index 'app_logs' for the last 1 hour.",
    "associate",
    ["index=app_logs", "ERROR", "CRITICAL", "earliest=-1h"],
    "Basic Splunk search syntax")

splunk("Write a Splunk query to compute the top 10 IP addresses generating HTTP 500 errors.",
    "associate",
    ["index=", "status=500", "top", "limit=10", "clientip"],
    "Top error-producing IPs aggregation")

splunk("Write a Splunk query using 'rex' to extract a field 'transaction_id' from raw log messages and compute average response time per transaction.",
    "senior",
    ["rex", "field=_raw", "transaction_id", "stats", "avg"],
    "[INFO] TxnID=TXN-8812 Action=checkout Latency=1420ms Status=200")

splunk("Write a Splunk query using 'timechart' to plot hourly error counts by severity level over the past 24 hours.",
    "associate",
    ["timechart", "span=1h", "count", "by", "severity", "earliest=-24h"],
    "Timechart visualization for incident trending")

splunk("Write a Splunk query using 'eval' to create a field 'is_slow' marking requests > 2000ms as 'Yes', else 'No', then compute the percentage of slow requests.",
    "senior",
    ["eval", "is_slow", "if", "response_time", "> 2000", "stats"],
    "Conditional field creation for latency thresholds")

# =========================================================================
# SECTION 13: GenAI Prompting & Operations (3 questions)
# =========================================================================
genai("Write an effective AI prompt to generate a comprehensive Sev-1 Post-Incident Review (PIR) template with timeline, root cause, impact analysis, and action items.",
    "associate",
    ["post-incident", "pir", "root cause", "timeline", "action items", "sev-1", "impact"])

genai("Write a prompt instructing AI to analyze a 50-line Kubernetes pod crash log and pinpoint the failing container, exit code, and suggested fix.",
    "associate",
    ["kubernetes", "crash log", "exit code", "root cause", "container", "fix"])

genai("Write a prompt for an AI assistant to convert a legacy Bash deployment script into an idempotent Ansible playbook with error handling.",
    "senior",
    ["ansible", "bash", "convert", "idempotent", "playbook", "error handling", "tasks"])

# =========================================================================
# VERIFY
# =========================================================================
assert len(Q) == 60, f"Expected exactly 60 questions, got {len(Q)}"

types_found = {q["type"] for q in Q}
assert types_found == {"mcq", "scenario", "coding", "splunk", "genai_prompt"}, f"Missing types: {types_found}"

diff_found = {q["difficulty"] for q in Q}
assert diff_found == {"associate", "senior"}, f"Missing difficulties: {diff_found}"

out = r"c:\Users\Lenovo\SRE-Assessment\question_sets\production_support.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(Q, f, indent=2, ensure_ascii=False)

# Print distribution summary
from collections import Counter
type_counts = Counter(q["type"] for q in Q)
diff_counts = Counter(q["difficulty"] for q in Q)
print(f"\nGenerated exactly {len(Q)} unique Production Support questions")
print(f"\nBy Type:  {dict(type_counts)}")
print(f"By Level: {dict(diff_counts)}")
print(f"\nSaved to: {out}")
