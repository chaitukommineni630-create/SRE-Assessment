import json
import os

questions = []
id_counter = 1

def add_q(q_type, question, difficulty, options=None, answer=None, keywords=None, snippet=None, weight=1):
    global id_counter
    item = {
        "id": id_counter,
        "type": q_type,
        "question": question,
        "difficulty": difficulty,
        "weight": weight
    }
    if options:
        item["options"] = options
        item["answer"] = answer
    if keywords:
        item["expected_keywords"] = keywords
        item["min_keyword_matches"] = 1
    if snippet:
        item["sample_snippet"] = snippet
    questions.append(item)
    id_counter += 1

# --- 1. ITSM & Process Management ---
add_q("mcq", "ITSM: What is the primary difference between Incident Management and Problem Management?", "associate", 
      ["Incident Management restores service quickly; Problem Management finds and resolves the root cause.",
       "Incident Management writes new code; Problem Management manages employee payroll.",
       "Incident Management deletes server backups; Problem Management monitors CPU load.",
       "There is no difference between them."], 
      "Incident Management restores service quickly; Problem Management finds and resolves the root cause.")

add_q("scenario", "ITSM SENIOR: A Sev-1 production outage occurs due to an unapproved emergency change deployed directly to primary datacenter. Outline your immediate triage, escalation path, and Change Advisory Board (CAB) post-incident policy update.", "senior",
      keywords=["incident commander", "cab", "emergency change", "rollback", "post-mortem", "escalation", "sla"],
      snippet="[CRITICAL] Emergency release v3.1.0 deployed by dev ohne CAB approval. Database migration schema mismatched.", weight=2)

add_q("mcq", "ITSM: What does SLA stand for in production support operations?", "associate",
      ["Service Level Agreement", "System Load Average", "Standard Local Area", "Support Level Outline"],
      "Service Level Agreement")


# --- 2. Large Scale Distributed Architecture & Middleware ---
add_q("scenario", "DISTRIBUTED ARCHITECTURE: Your multi-datacenter microservices deployment uses Kafka for event streaming. Consumers report a lag of 500,000 messages on topic `orders-v1`. How do you diagnose consumer group lag vs broker bottleneck?", "senior",
      keywords=["kafka", "consumer lag", "partition", "offset", "rebalance", "broker", "throughput"],
      snippet="kafka-consumer-groups --bootstrap-server kafka:9092 --describe --group order-processors\nGROUP           TOPIC           PARTITION  CURRENT-OFFSET  LOG-END-OFFSET  LAG\norder-group     orders-v1       0          1200450         1700450         500000", weight=2)

add_q("mcq", "DISTRIBUTED ARCHITECTURE: Which middleware component provides asynchronous messaging and decoupled event handling between microservices?", "associate",
      ["Apache Kafka / RabbitMQ", "Nginx Reverse Proxy", "MySQL Database", "Docker Container"],
      "Apache Kafka / RabbitMQ")

add_q("scenario", "DISTRIBUTED ARCHITECTURE: Compare Monolithic vs Microservices architecture from a production support & failure isolation standpoint during a high-traffic sale event.", "associate",
      keywords=["blast radius", "isolation", "monolith", "microservices", "scaling", "decoupled"], weight=2)


# --- 3. Troubleshooting: Infra, Network, DB, Web Services, HTTP Errors, Batch Jobs ---
# Infra
add_q("scenario", "INFRA TROUBLESHOOTING: Linux server load average is 32.0 on an 8-core CPU system. `top` shows high `%wa` (I/O wait). What commands do you execute to pinpoint the exact process causing disk bottleneck?", "associate",
      keywords=["iotop", "iostat", "top", "wa", "disk i/o", "pidstat"],
      snippet="top - 20:30:00 up 45 days, 4:10,  load average: 32.10, 28.40, 22.15\n%Cpu(s):  2.1 us,  1.5 sy,  0.0 ni,  2.4 id, 94.0 wa,  0.0 hi,  0.0 si", weight=2)

add_q("scenario", "INFRA SENIOR: A Java application process is consuming 98% RAM and crashing with `java.lang.OutOfMemoryError: Metaspace`. How do you collect and analyze diagnostics before container termination?", "senior",
      keywords=["metaspace", "jmap", "jcmd", "classloader", "heap dump", "memory leak"],
      snippet="java.lang.OutOfMemoryError: Metaspace\n  at java.lang.ClassLoader.defineClass1(Native Method)", weight=2)

# Network
add_q("scenario", "NETWORK TROUBLESHOOTING: Microservice A cannot communicate with Microservice B at `api.internal:8080`. Describe your network troubleshooting workflow from layer 3 to layer 7.", "associate",
      keywords=["ping", "traceroute", "mtr", "telnet", "nc", "curl", "dns", "dig"],
      snippet="curl: (7) Failed to connect to api.internal port 8080: Connection refused", weight=2)

# DB
add_q("scenario", "DATABASE SENIOR: A PostgreSQL / MySQL primary database cluster experiences thread pool exhaustion and query deadlocks during peak hours. How do you identify blocking PIDs and optimize connection pool parameters?", "senior",
      keywords=["pg_stat_activity", "show processlist", "kill", "connection pool", "deadlock", "max_connections", "lock wait"],
      snippet="[ERROR] InnoDB: Lock wait timeout exceeded; try restarting transaction. Active transactions: 450", weight=2)

# Web Services & HTTP Errors
add_q("mcq", "HTTP ERRORS: Which HTTP response status code indicates a '502 Bad Gateway' error?", "associate",
      ["502", "500", "504", "403"], "502")

add_q("scenario", "HTTP ERRORS SENIOR: Nginx reverse proxy returns 504 Gateway Timeout while upstream application logs show zero incoming requests. Where is the request getting dropped?", "senior",
      keywords=["nginx", "upstream", "firewall", "security group", "load balancer", "timeout", "proxy_pass"],
      snippet="2026/08/17 20:35:00 [error] 1420#0: *5512 upstream timed out (110: Connection timed out) while connecting to upstream", weight=2)

# Batch Jobs
add_q("scenario", "BATCH PROCESS: A nightly cron job processing settlement data failed midway due to a corrupt CSV record. How do you design idempotent batch re-execution and data validation?", "associate",
      keywords=["idempotent", "cron", "re-run", "checkpoint", "validation", "rollback", "bad record"],
      snippet="CRON ERROR [02:00:00]: Line 45201 invalid field count: Expected 12, got 10. Process aborted.", weight=2)


# --- 4. SRE & Cloud Ops ---
add_q("mcq", "SRE: What is an Error Budget in Site Reliability Engineering?", "associate",
      ["The maximum allowable downtime or unreliability calculated from an SLO (e.g. 99.9% uptime = 0.1% budget)",
       "The money spent on software licenses",
       "The fine paid to customers after an outage",
       "The budget allocated for purchasing dev laptops"],
      "The maximum allowable downtime or unreliability calculated from an SLO (e.g. 99.9% uptime = 0.1% budget)")

add_q("mcq", "APM TOOLS: Which tool is specifically designed for Application Performance Monitoring and distributed tracing?", "associate",
      ["AppDynamics / Datadog / Dynatrace", "Microsoft Notepad", "Bash Shell", "GitLab CI"],
      "AppDynamics / Datadog / Dynatrace")

add_q("scenario", "CLOUD OPS SENIOR: A Cloud Foundry (PCF) or AWS Elastic Kubernetes (EKS) deployment auto-scaler fails to launch new pods under sudden 10x traffic burst. How do you diagnose quota limits vs resource starvation?", "senior",
      keywords=["hpa", "auto-scale", "quota", "limits", "cpu throttling", "pending pods", "node capacity"],
      snippet="0/12 nodes are available: 12 Insufficient memory, 4 Insufficient cpu.", weight=2)


# --- 5. DevOps & CI/CD ---
add_q("mcq", "DEVOPS: What is the main benefit of a Blue-Green deployment strategy?", "associate",
      ["Zero-downtime deployments and instant rollback capability by switching router traffic between identical environments",
       "It makes code run 10x faster",
       "It removes the need for automated testing",
       "It deletes old log files automatically"],
      "Zero-downtime deployments and instant rollback capability by switching router traffic between identical environments")


# --- 6. Python & Splunk SPL Coding Exercises ---
add_q("coding", "PYTHON CODING ASSOCIATE: Write a Python script to parse a log file `app.log` and count occurrences of status codes 200, 404, and 500.", "associate",
      keywords=["with open", "readline", "count", "dict", "500", "404", "200"],
      snippet="192.168.1.10 - - [17/Aug/2026:20:00:00] \"GET /api/v1/users HTTP/1.1\" 500 123", weight=2)

add_q("coding", "PYTHON CODING SENIOR: Write a Python script using `subprocess` and `re` to execute `df -h`, parse stdout, and trigger an alert if any mount point exceeds 90% disk usage.", "senior",
      keywords=["import subprocess", "subprocess.run", "capture_output", "re.search", "int", "> 90"], weight=2)

add_q("splunk", "SPLUNK SPL ASSOCIATE: Write a Splunk SPL query to count HTTP 500 errors grouped by URI path for the past 1 hour.", "associate",
      keywords=["index=", "500", "stats", "count", "by", "uri"], weight=2)

add_q("splunk", "SPLUNK SPL SENIOR: Write a Splunk SPL query using `rex` to extract `user_id` and `response_time_ms`, then compute the 95th percentile latency per user.", "senior",
      keywords=["rex", "field=_raw", "perc95", "stats", "by", "user_id"],
      snippet="[INFO] User=usr_9981 Action=checkout Latency=1420ms Status=200", weight=2)

add_q("genai_prompt", "GENAI PROMPTING: Write an effective operational prompt for an AI assistant to analyze a 50-line Kubernetes pod crash log and extract the failing container command.", "associate",
      keywords=["kubernetes", "crash log", "root cause", "extract", "failing command", "fix"], weight=2)

# Fill remaining 40 MCQs covering all whiteboard topics with associate & senior tags
more_mcqs = [
    ("ITSM: Which document describes approved change windows and rollback procedures?", "associate", ["Change Request / RFC", "Employee Contract", "Meeting Minutes", "Marketing Plan"], "Change Request / RFC"),
    ("ITSM: What does MTTR stand for?", "associate", ["Mean Time To Recover", "Maximum Time To Repair", "Minimum Time To Respond", "Mean Time To Release"], "Mean Time To Recover"),
    ("ARCHITECTURE: What is the primary role of an API Gateway in a microservices ecosystem?", "associate", ["Routing, authentication, rate limiting, and request transformation", "Executing SQL queries", "Compiling Java code", "Storing user session cookies in browser"], "Routing, authentication, rate limiting, and request transformation"),
    ("ARCHITECTURE SENIOR: In a multi-datacenter active-active setup, what mechanism prevents split-brain scenario during WAN partition?", "senior", ["Quorum consensus protocol (e.g. Raft / Paxos)", "Increasing CPU limit", "Restarting load balancer", "Disabling DNS"], "Quorum consensus protocol (e.g. Raft / Paxos)"),
    ("INFRA: Which Linux command is used to display disk space utilization per directory?", "associate", ["du -sh", "free -m", "uname -a", "netstat -tuln"], "du -sh"),
    ("INFRA SENIOR: What does an I/O wait (%wa) percentage above 50% in `top` indicate?", "senior", ["The CPU is waiting for slow disk or network storage responses", "CPU is running too fast", "RAM is completely empty", "Network card is unplugged"], "The CPU is waiting for slow disk or network storage responses"),
    ("NETWORK: Which tool measures network latency and packet loss along every hop to a destination?", "associate", ["mtr / traceroute", "chmod", "ls", "grep"], "mtr / traceroute"),
    ("NETWORK: What port is standard for HTTPS encrypted traffic?", "associate", ["443", "80", "22", "8080"], "443"),
    ("DATABASE: What is the primary cause of connection pool exhaustion in production web applications?", "associate", ["Leaked connections that are acquired but never closed in code", "Fast query execution", "Too much RAM on server", "Low network traffic"], "Leaked connections that are acquired but never closed in code"),
    ("DATABASE SENIOR: Which database isolation level prevents Phantom Reads but can cause higher serialization failure rates?", "senior", ["SERIALIZABLE", "READ COMMITTED", "READ UNCOMMITTED", "REPEATABLE READ"], "SERIALIZABLE"),
    ("MIDDLEWARE: What happens when a Kafka consumer group has fewer consumers than topic partitions?", "associate", ["Some consumers will read from multiple partitions to cover all partitions", "Kafka crashes", "Messages are lost", "The topic is deleted"], "Some consumers will read from multiple partitions to cover all partitions"),
    ("WEB SERVICES: What does HTTP status code 401 Unauthorized signify?", "associate", ["Authentication credentials are missing or invalid", "Server crashed", "Resource not found", "Request payload too large"], "Authentication credentials are missing or invalid"),
    ("WEB SERVICES: What does HTTP status code 403 Forbidden signify?", "associate", ["Client is authenticated but lacks permission to access the resource", "Invalid URL syntax", "Server gateway timeout", "Database offline"], "Client is authenticated but lacks permission to access the resource"),
    ("BATCH PROCESS: How can you ensure a batch cron job does not run duplicate concurrent instances if a prior job runs long?", "associate", ["Use a file lock (`flock`) or PID lockfile guard", "Increase server RAM", "Delete the cron file", "Rename the script"], "Use a file lock (`flock`) or PID lockfile guard"),
    ("SRE: What is the relationship between SLO and SLI?", "associate", ["SLI is the actual measured metric; SLO is the target goal set for that metric", "SLO is a backup script; SLI is a load balancer", "SLI is an HTTP error; SLO is a database lock", "They are identical terms"], "SLI is the actual measured metric; SLO is the target goal set for that metric"),
    ("SRE: Which metrics are known as the 'Four Golden Signals' of monitoring in SRE?", "associate", ["Latency, Traffic, Errors, and Saturation", "CPU, RAM, Disk, and Network", "Cost, Revenue, Users, and Clicks", "Builds, Tests, Commits, and Deploys"], "Latency, Traffic, Errors, and Saturation"),
    ("CLOUD OPS: What does an AWS EC2 instance status check failure 'System Status Check Failed' indicate?", "senior", ["An issue with the underlying AWS physical host or hardware", "An application syntax error in Python", "A broken CSS file", "Invalid HTTP password"], "An issue with the underlying AWS physical host or hardware"),
    ("DEVOPS: What is Git `cherry-pick` used for?", "associate", ["Applying a specific commit from one branch onto another branch", "Deleting a remote repository", "Creating a new docker container", "Installing python packages"], "Applying a specific commit from one branch onto another branch"),
    ("DEVOPS SENIOR: What is Canary Deployment strategy?", "senior", ["Rolling out changes to a small subset of users (e.g. 5%) before full fleet deployment", "Deploying changes at 5 AM", "Deploying code without testing", "Replacing all servers at once"], "Rolling out changes to a small subset of users (e.g. 5%) before full fleet deployment"),
    ("SCRIPTING: In Bash, what does `$?` represent?", "associate", ["The exit status code of the last executed command (0 = success)", "The current user name", "The process ID", "The total argument count"], "The exit status code of the last executed command (0 = success)"),
]

for item in more_mcqs:
    if len(item) == 4:
        q_text, diff, opts, ans = item
        add_q("mcq", q_text, diff, options=opts, answer=ans)
    else:
        q_text, diff, opts, ans = item[:4]
        add_q("mcq", q_text, diff, options=opts, answer=ans)

# Expand to reach 65+ questions to guarantee robust pool coverage
extra_mcqs = [
    ("ITSM: What is the main purpose of a Post-Incident Review (PIR)?", "associate", ["To identify root cause and create preventive action items in a blameless culture", "To penalize the engineer on call", "To delete server logs", "To delay customer notifications"], "To identify root cause and create preventive action items in a blameless culture"),
    ("ARCHITECTURE: What is a Circuit Breaker pattern in microservices?", "associate", ["A resilience pattern that prevents cascading failures by failing fast when an upstream service is down", "A hardware fuse in the server room", "A script that formats JSON", "A database index type"], "A resilience pattern that prevents cascading failures by failing fast when an upstream service is down"),
    ("INFRA: Which command checks available free memory in megabytes in Linux?", "associate", ["free -m", "ls -lh", "pwd", "cat /etc/hosts"], "free -m"),
    ("NETWORK: What is the function of DNS (Domain Name System)?", "associate", ["Translates human-readable domain names (e.g. example.com) to IP addresses", "Encrypts web traffic", "Executes SQL queries", "Monitors CPU heat"], "Translates human-readable domain names (e.g. example.com) to IP addresses"),
    ("DATABASE: What is an index in a database table used for?", "associate", ["To speed up data retrieval queries at the cost of additional storage and write overhead", "To encrypt user passwords", "To delete duplicate rows", "To format output text"], "To speed up data retrieval queries at the cost of additional storage and write overhead"),
    ("WEB SERVICES: Which HTTP status code represents '404 Not Found'?", "associate", ["404", "200", "500", "302"], "404"),
    ("SRE: What does MTBF stand for?", "associate", ["Mean Time Between Failures", "Maximum Time Before Fixing", "Minimum Time Between Releases", "Mean Time Before Flash"], "Mean Time Between Failures"),
    ("CLOUD OPS: What does Kubernetes Pod Readiness Probe do?", "associate", ["Determines if a container is ready to accept network traffic", "Deletes crashed containers", "Generates SSL certs", "Monitors git commits"], "Determines if a container is ready to accept network traffic"),
    ("DEVOPS: What does `git status` command display?", "associate", ["The state of the working directory and staging area", "Server CPU load", "Database query execution time", "System memory usage"], "The state of the working directory and staging area"),
    ("SCRIPTING: In Python, which standard library module is used for regular expressions?", "associate", ["re", "os", "sys", "json"], "re"),
]

for q_text, diff, opts, ans in extra_mcqs:
    add_q("mcq", q_text, diff, options=opts, answer=ans)


output_path = r"c:\Users\Lenovo\SRE-Assessment\question_sets\production_support.json"
os.makedirs(os.path.dirname(output_path), exist_ok=True)
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(questions, f, indent=2)

print(f"Successfully generated {len(questions)} whiteboard-aligned Production Support questions with difficulty tags in {output_path}")
