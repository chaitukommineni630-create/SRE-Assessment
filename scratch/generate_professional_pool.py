import json, os

Q = []
_id = 0

def add_q(q_type, diff, q_text, expected=None, options=None, ans=None, snippet=None):
    global _id; _id += 1
    item = {"id": _id, "type": q_type, "question": q_text, "difficulty": diff, "weight": 2 if q_type != 'mcq' else 1}
    if expected: item["expected_keywords"] = expected; item["min_keyword_matches"] = 1
    if options: item["options"] = options; item["answer"] = ans
    if snippet: item["sample_snippet"] = snippet
    Q.append(item)

def generate_associate_questions():
    # 60 Associate Questions (< 4 Years)
    diff = "associate"
    
    # -- ITSM (10) --
    add_q("mcq", diff, "In ITIL, what is the primary objective of Incident Management?", None, ["Restore normal service operation as quickly as possible", "Find the root cause of issues", "Approve major changes", "Manage software licenses"], "Restore normal service operation as quickly as possible")
    add_q("mcq", diff, "Which of the following describes an SLO (Service Level Objective)?", None, ["An internal target for system reliability, like 99.9% uptime", "A legally binding contract with customers", "A dashboard showing server CPU", "An error code returned by a load balancer"], "An internal target for system reliability, like 99.9% uptime")
    add_q("mcq", diff, "What is a 'Runbook' in production support?", None, ["A documented set of procedures to resolve common incidents", "A book of database passwords", "A log of all user activities", "A type of load balancer"], "A documented set of procedures to resolve common incidents")
    add_q("mcq", diff, "What happens during a Post-Incident Review (PIR)?", None, ["The team identifies root causes and creates preventive action items in a blameless culture", "The engineer responsible is penalized", "Servers are automatically restarted", "All logs are deleted to save space"], "The team identifies root causes and creates preventive action items in a blameless culture")
    add_q("scenario", diff, "A user reports they cannot access the internal portal. Describe your initial triage steps.", ["ping", "nslookup", "curl", "logs", "network", "browser cache", "authentication"], "User: 'Portal is down for me'")
    add_q("scenario", diff, "An alert fires for 'High CPU Usage > 90% on Web Node 3'. What is your immediate action plan to stabilize the node?", ["top", "htop", "ps", "restart", "kill", "traffic", "load balancer"])
    add_q("scenario", diff, "A routine change request to update an SSL certificate caused an outage. How do you handle this incident?", ["rollback", "incident", "revert", "communicate", "update", "verify"])
    add_q("mcq", diff, "What is the difference between an Incident and a Problem?", None, ["An Incident is an unplanned interruption; a Problem is the underlying cause of one or more Incidents", "An Incident is hardware; a Problem is software", "An Incident is planned downtime; a Problem is unplanned", "They are the same"], "An Incident is an unplanned interruption; a Problem is the underlying cause of one or more Incidents")
    add_q("mcq", diff, "What is MTTR?", None, ["Mean Time To Recover", "Maximum Time To Repair", "Minimum Time To Respond", "Mean Time To Release"], "Mean Time To Recover")
    add_q("scenario", diff, "You receive an escalation that the nightly backup failed. Where do you look first?", ["logs", "disk space", "cron", "permissions", "backup agent"])

    # -- Architecture & Middleware (10) --
    add_q("mcq", diff, "What is the primary function of a Load Balancer?", None, ["Distribute incoming network traffic across multiple servers", "Store database backups", "Compile application code", "Encrypt network traffic"], "Distribute incoming network traffic across multiple servers")
    add_q("mcq", diff, "Which architecture pattern involves breaking down a large application into small, independent services?", None, ["Microservices", "Monolithic", "Mainframe", "Serverless"], "Microservices")
    add_q("mcq", diff, "What is the role of an API Gateway?", None, ["Routing, rate limiting, and authentication for incoming API calls", "Running complex SQL queries", "Hosting HTML files", "Managing physical network switches"], "Routing, rate limiting, and authentication for incoming API calls")
    add_q("mcq", diff, "In messaging queues like RabbitMQ, what does 'Publish/Subscribe' mean?", None, ["A sender broadcasts messages to multiple receivers asynchronously", "A synchronous database transaction", "A user signing up for an email newsletter", "A way to compile code faster"], "A sender broadcasts messages to multiple receivers asynchronously")
    add_q("scenario", diff, "A microservice is repeatedly crashing under load. How does a Circuit Breaker pattern help?", ["resilience", "fail fast", "cascading", "upstream", "timeout"])
    add_q("mcq", diff, "What is a Dead Letter Queue (DLQ)?", None, ["A queue that stores messages that could not be processed successfully", "A queue for deleted user accounts", "A database table for archived data", "A log file for server errors"], "A queue that stores messages that could not be processed successfully")
    add_q("scenario", diff, "You observe that consumer lag in a Kafka topic is increasing steadily. What does this mean and how do you investigate?", ["consumer", "lag", "processing", "offset", "throughput", "scale"])
    add_q("mcq", diff, "Which HTTP header is commonly used for distributed tracing across microservices?", None, ["X-Correlation-ID / Traceparent", "Content-Type", "User-Agent", "Authorization"], "X-Correlation-ID / Traceparent")
    add_q("scenario", diff, "Describe the difference between active-active and active-passive redundancy.", ["load", "standby", "failover", "traffic", "downtime"])
    add_q("mcq", diff, "What does CDN stand for?", None, ["Content Delivery Network", "Centralized Data Node", "Computed Directory Name", "Cascading Data Network"], "Content Delivery Network")

    # -- Infrastructure & Network (10) --
    add_q("mcq", diff, "Which Linux command displays active network connections and listening ports?", None, ["netstat / ss", "ls", "chmod", "top"], "netstat / ss")
    add_q("scenario", diff, "A server is unresponsive. You can SSH in, but commands are extremely slow. 'top' shows load average of 50 on a 4-core machine. What next?", ["iostat", "dmesg", "oom", "process", "memory", "cpu", "kill"])
    add_q("mcq", diff, "What does the 'df -h' command do?", None, ["Shows disk filesystem space usage in human-readable format", "Deletes files recursively", "Downloads files from the internet", "Shows memory usage"], "Shows disk filesystem space usage in human-readable format")
    add_q("mcq", diff, "What is the default port for HTTPS?", None, ["443", "80", "22", "8080"], "443")
    add_q("scenario", diff, "An application cannot connect to an external API at api.example.com. Walk through your network troubleshooting steps.", ["ping", "telnet", "curl", "dns", "nslookup", "firewall", "proxy"])
    add_q("mcq", diff, "What does a 502 Bad Gateway error indicate?", None, ["The reverse proxy received an invalid response from the backend server", "The user password was wrong", "The server is out of memory", "The requested file is missing"], "The reverse proxy received an invalid response from the backend server")
    add_q("mcq", diff, "Which command measures network latency to a destination address?", None, ["ping", "mkdir", "chown", "grep"], "ping")
    add_q("scenario", diff, "Disk space on /var/log is at 100%. How do you safely free up space without crashing running applications?", ["logrotate", "truncate", "du", "rm", "compress", "gzip", "lsof"])
    add_q("mcq", diff, "What does 'chmod 644' mean?", None, ["Owner: Read/Write, Group: Read, Others: Read", "Full access for everyone", "No access for anyone", "Execute access for owner only"], "Owner: Read/Write, Group: Read, Others: Read")
    add_q("scenario", diff, "A user gets a 403 Forbidden error when accessing a web page. What does this mean and where do you look?", ["permissions", "WAF", "ACL", "authentication", "logs", "nginx"])

    # -- Database (10) --
    add_q("mcq", diff, "What is the purpose of a database index?", None, ["To speed up data retrieval queries", "To encrypt passwords", "To delete old data", "To backup the database"], "To speed up data retrieval queries")
    add_q("scenario", diff, "A developer reports their SQL query is running very slowly. How do you analyze the query performance?", ["EXPLAIN", "execution plan", "index", "scan", "slow query log"])
    add_q("mcq", diff, "What does ACID stand for in databases?", None, ["Atomicity, Consistency, Isolation, Durability", "Automatic, Cloud, Integrated, Distributed", "Always, Correct, Instant, Delivered", "Application, Cache, Index, Data"], "Atomicity, Consistency, Isolation, Durability")
    add_q("scenario", diff, "The application logs show 'Connection Pool Exhausted' errors. What are the potential causes?", ["leak", "timeout", "max connections", "long running", "traffic spike"])
    add_q("mcq", diff, "What is a Foreign Key?", None, ["A constraint that links a column to the primary key of another table", "A password used for database access", "An index on a text column", "A backup file"], "A constraint that links a column to the primary key of another table")
    add_q("scenario", diff, "You need to update 1 million rows in a production database. How do you do this safely without locking the table for too long?", ["batch", "chunk", "transaction", "off-peak", "throttle"])
    add_q("mcq", diff, "What does a database transaction ROLLBACK do?", None, ["Undoes all changes made within the current transaction", "Backs up the database", "Restarts the database server", "Deletes the table"], "Undoes all changes made within the current transaction")
    add_q("mcq", diff, "Which SQL statement is used to filter records?", None, ["WHERE", "ORDER BY", "GROUP BY", "SELECT"], "WHERE")
    add_q("scenario", diff, "A deadlock occurs between two application threads. How do you resolve and prevent it?", ["kill", "retry", "order", "locks", "transactions"])
    add_q("mcq", diff, "What is read replication?", None, ["Copying data to secondary databases to scale out read queries", "Compressing database files", "Encrypting data at rest", "A type of SQL injection"], "Copying data to secondary databases to scale out read queries")

    # -- Cloud, DevOps, CI/CD (10) --
    add_q("mcq", diff, "What is a major benefit of Docker containers?", None, ["They package an application and its dependencies for consistent deployment", "They make hardware run faster", "They eliminate the need for databases", "They automatically write code"], "They package an application and its dependencies for consistent deployment")
    add_q("mcq", diff, "What does CI/CD stand for?", None, ["Continuous Integration / Continuous Deployment", "Code Inspection / Code Delivery", "Cloud Infrastructure / Cloud Data", "Centralized Information / Centralized Data"], "Continuous Integration / Continuous Deployment")
    add_q("scenario", diff, "A deployment pipeline failed at the 'Integration Test' stage. What are your troubleshooting steps?", ["logs", "build", "pipeline", "revert", "test results", "environment"])
    add_q("mcq", diff, "What is 'Infrastructure as Code' (IaC)?", None, ["Managing and provisioning infrastructure through machine-readable definition files", "Writing code directly on production servers", "A programming language used by network switches", "A type of database"], "Managing and provisioning infrastructure through machine-readable definition files")
    add_q("scenario", diff, "Describe how a Blue-Green deployment strategy works and its benefits.", ["zero downtime", "rollback", "traffic switch", "environments", "router"])
    add_q("mcq", diff, "Which git command is used to download the latest changes from a remote repository?", None, ["git pull", "git commit", "git push", "git init"], "git pull")
    add_q("scenario", diff, "A developer accidentally merged broken code into the main branch, causing the build to fail. How do you recover?", ["revert", "reset", "rollback", "pipeline", "hotfix"])
    add_q("mcq", diff, "What is Kubernetes primarily used for?", None, ["Container orchestration, scaling, and management", "Writing frontend code", "Hosting DNS records", "Creating virtual machines"], "Container orchestration, scaling, and management")
    add_q("mcq", diff, "In AWS, what is an EC2 instance?", None, ["A virtual server in the cloud", "A database service", "A load balancer", "A storage bucket"], "A virtual server in the cloud")
    add_q("scenario", diff, "An application deployed on Kubernetes is stuck in 'CrashLoopBackOff'. How do you investigate?", ["kubectl logs", "describe pod", "events", "exit code", "liveness probe", "OOMKilled"])

    # -- Coding & Splunk (10) --
    add_q("coding", diff, "Write a Python script that reads a file 'server.log' and counts the number of times 'ERROR' appears.", ["open", "read", "count", "ERROR", "with"], "Parse log file in Python")
    add_q("coding", diff, "Write a shell command or script using 'grep' and 'awk' to extract all IP addresses from an access log file.", ["grep", "awk", "print", "regex", "$1"], "Extract IPs from access.log")
    add_q("coding", diff, "Write a Python function to send a GET request to 'http://api.internal/health' and return True if status is 200.", ["requests", "get", "status_code", "200", "return"], "Healthcheck API")
    add_q("coding", diff, "Write a Python script to find all files in a directory larger than 100MB.", ["os.walk", "getsize", "104857600", "print", "path"], "Find large files")
    add_q("coding", diff, "Write a simple Bash script that restarts a service named 'app-daemon' and logs the timestamp.", ["systemctl", "restart", "date", "echo", ">>", "log"], "Restart service script")
    add_q("splunk", diff, "Write a Splunk SPL query to find all events containing 'Exception' in the index 'prod_apps'.", ["index=prod_apps", "Exception", "search"], "Basic Splunk search")
    add_q("splunk", diff, "Write a Splunk SPL query to count the number of 500 errors by host.", ["status=500", "stats", "count", "by", "host"], "Splunk count by host")
    add_q("splunk", diff, "Write a Splunk SPL query to display the top 10 most visited URLs from access logs.", ["top", "limit=10", "url", "uri"], "Splunk top command")
    add_q("splunk", diff, "Write a Splunk SPL query to extract a transaction ID using regex from a raw log event.", ["rex", "field=_raw", "transaction_id", "(?i)"], "Splunk rex command")
    add_q("splunk", diff, "Write a Splunk SPL query to chart the average response time over the last 24 hours in 1-hour intervals.", ["timechart", "span=1h", "avg", "response_time"], "Splunk timechart")

def generate_senior_questions():
    # 60 Senior Questions (>= 4 Years)
    diff = "senior"
    
    # -- ITSM, Architecture, SRE (15) --
    add_q("scenario", diff, "A massive DDOS attack hits your payment gateway. Traffic has spiked 10,000%. Walk through your incident command, mitigation strategy, and communications.", ["WAF", "rate limit", "blackhole", "CDN", "scale", "incident commander", "communication"])
    add_q("mcq", diff, "In a high-throughput distributed system, what is 'Backpressure'?", None, ["A mechanism for a slow downstream system to signal an upstream system to slow down", "A type of database index", "A network routing protocol", "Increasing server CPU voltage"], "A mechanism for a slow downstream system to signal an upstream system to slow down")
    add_q("scenario", diff, "You are designing a multi-region active-active deployment for a stateful application. Describe how you handle database replication and split-brain resolution.", ["quorum", "replication lag", "consensus", "paxos", "raft", "failover", "conflict resolution"])
    add_q("mcq", diff, "Which consistency model guarantees that all readers see the same data at the same time, regardless of which node they query?", None, ["Strong Consistency", "Eventual Consistency", "Causal Consistency", "Read-Your-Writes Consistency"], "Strong Consistency")
    add_q("scenario", diff, "An Error Budget is depleted for the month. What actions does SRE enforce based on standard SRE principles?", ["freeze", "reliability", "feature", "post-mortem", "prioritize", "SLO"])
    add_q("mcq", diff, "What is the primary difference between a Service Level Indicator (SLI) and a Service Level Objective (SLO)?", None, ["An SLI is a quantitative measure (e.g. 99.5%); an SLO is a target value for that indicator (e.g. >= 99.9%)", "They are identical", "SLO is for hardware; SLI is for software", "SLI is a contract; SLO is a metric"], "An SLI is a quantitative measure (e.g. 99.5%); an SLO is a target value for that indicator (e.g. >= 99.9%)")
    add_q("scenario", diff, "A critical 3rd-party API your system depends on starts responding with 30-second latencies, causing cascading thread pool exhaustion on your servers. How do you mitigate?", ["circuit breaker", "timeout", "degrade", "fail fast", "fallback", "bulkhead"])
    add_q("mcq", diff, "What is the 'Thundering Herd' problem?", None, ["A sudden spike in concurrent requests that occurs when a heavily requested resource becomes available (e.g. cache expiration)", "A database backup failure", "A type of network attack", "A kernel panic"], "A sudden spike in concurrent requests that occurs when a heavily requested resource becomes available (e.g. cache expiration)")
    add_q("scenario", diff, "Design a centralized logging and telemetry architecture for a 500-microservice environment generating 10TB of logs daily.", ["ELK", "Splunk", "Kafka", "buffer", "sampling", "retention", "index", "cost"])
    add_q("mcq", diff, "What is a 'Canary Release'?", None, ["Rolling out a new version to a small percentage of users to validate stability before a full rollout", "Testing code in a lower environment", "A type of load test", "Deleting old servers"], "Rolling out a new version to a small percentage of users to validate stability before a full rollout")
    add_q("scenario", diff, "During a major release, database migrations locked the primary 'users' table for 15 minutes, causing a complete platform outage. How do you prevent this in the future?", ["backward compatible", "zero downtime", "online schema change", "pt-online-schema-change", "ghost", "lock wait"])
    add_q("mcq", diff, "What does 'Idempotent' mean in the context of APIs and background jobs?", None, ["Multiple identical requests have the same effect as a single request", "The request will always fail", "The request is encrypted", "The request requires authentication"], "Multiple identical requests have the same effect as a single request")
    add_q("scenario", diff, "Explain the CAP theorem and how it applies to choosing between Cassandra (AP) and PostgreSQL (CP) for a global user profile service.", ["consistency", "availability", "partition tolerance", "tradeoff", "eventual consistency"])
    add_q("mcq", diff, "Which pattern prevents cascading failures by isolating resources into distinct pools?", None, ["Bulkhead Pattern", "Singleton Pattern", "Observer Pattern", "Decorator Pattern"], "Bulkhead Pattern")
    add_q("scenario", diff, "A legacy monolith takes 45 minutes to boot. SRE is tasked to reduce this to under 5 minutes to allow auto-scaling. Where do you start?", ["profile", "lazy load", "cache", "initialization", "dependencies", "startup"])

    # -- Infrastructure, Network, DB (15) --
    add_q("scenario", diff, "A Linux server is dropping network packets under high load. NIC ring buffers and somaxconn limits are suspected. How do you tune the kernel to handle 100k connections?", ["sysctl", "tcp_tw_reuse", "somaxconn", "netstat", "ip link", "ring buffer", "nf_conntrack"])
    add_q("mcq", diff, "What tool traces system calls and signals in Linux?", None, ["strace", "curl", "ping", "tar"], "strace")
    add_q("scenario", diff, "A Java application throws 'java.lang.OutOfMemoryError: Metaspace'. Describe your JVM memory troubleshooting approach.", ["metaspace", "classloader", "jmap", "jcmd", "heap dump", "leak", "garbage collection"])
    add_q("mcq", diff, "Which filesystem type is generally preferred for large-scale database servers on Linux due to performance and journaling?", None, ["XFS / EXT4", "FAT32", "NTFS", "HFS+"], "XFS / EXT4")
    add_q("scenario", diff, "A PostgreSQL database exhibits high CPU and I/O wait due to transaction ID wraparound vacuuming. How do you resolve and tune autovacuum?", ["vacuum", "txid", "wraparound", "autovacuum", "freeze", "pg_stat_activity", "maintenance_work_mem"])
    add_q("mcq", diff, "What does BGP stand for in networking?", None, ["Border Gateway Protocol", "Basic Grid Protocol", "Broadband Gateway Process", "Binary Generic Packet"], "Border Gateway Protocol")
    add_q("scenario", diff, "TCP connections are stuck in 'CLOSE_WAIT' state on your API servers, eventually causing the servers to reject new connections. What is the root cause?", ["application bug", "socket", "close", "file descriptor", "leak", "keepalive"])
    add_q("mcq", diff, "In TLS/SSL handshake, what is the role of the Certificate Authority (CA)?", None, ["To digitally sign and validate the identity of the server", "To encrypt the payload", "To compress the data", "To balance the load"], "To digitally sign and validate the identity of the server")
    add_q("scenario", diff, "A slow SQL query uses a full table scan despite an index existing on the column. Why might the query optimizer ignore the index, and how do you fix it?", ["cardinality", "statistics", "analyze", "explain", "data distribution", "function", "cast"])
    add_q("mcq", diff, "What is the purpose of database connection pooling (e.g., PgBouncer, HikariCP)?", None, ["To maintain a cache of database connections to reuse, reducing connection overhead", "To encrypt database passwords", "To run queries faster", "To compress database backups"], "To maintain a cache of database connections to reuse, reducing connection overhead")
    add_q("scenario", diff, "Kafka producer latency has spiked to 500ms. Acks=all is configured. How do you diagnose broker disk vs network vs replication bottlenecks?", ["iostat", "isr", "replication", "acks", "batch.size", "network", "throughput"])
    add_q("mcq", diff, "What is an Ingress Controller in Kubernetes?", None, ["An API object that manages external access to the services in a cluster, typically HTTP", "A database engine", "A container runtime", "A CI/CD pipeline tool"], "An API object that manages external access to the services in a cluster, typically HTTP")
    add_q("scenario", diff, "A microservice deployment in Kubernetes randomly kills pods with 'OOMKilled'. Memory limits are 2GB. However, application metrics show only 500MB used. What is happening?", ["off-heap", "jvm", "native memory", "cgroups", "buffer", "cache", "memory leak"])
    add_q("mcq", diff, "What does 'SNI' (Server Name Indication) solve in HTTPS?", None, ["Allows multiple secure websites (different certificates) to be served off the same IP address", "Makes encryption 10x faster", "Replaces DNS entirely", "Blocks DDoS attacks"], "Allows multiple secure websites (different certificates) to be served off the same IP address")
    add_q("scenario", diff, "An application writes heavily to a network-attached storage (NFS/EFS) causing locking issues and high wait times. How do you re-architect the storage layer?", ["object storage", "S3", "block storage", "EBS", "cache", "async", "iops"])

    # -- Coding & Splunk (20) --
    add_q("coding", diff, "Write a Python script that continuously tails a log file, parses out JSON payloads, and alerts if 'latency_ms' exceeds 1000.", ["tail", "json.loads", "yield", "generator", "> 1000", "alert"], "Real-time log tailing and JSON parsing")
    add_q("coding", diff, "Write a Python script to parallelize ping checks to 1000 IP addresses using ThreadPoolExecutor.", ["concurrent.futures", "ThreadPoolExecutor", "submit", "ping", "subprocess", "map"], "Concurrent network scanning")
    add_q("coding", diff, "Write a Python function to query a PostgreSQL database, fetch 1 million rows in chunks, and write them to a CSV efficiently.", ["cursor", "fetchmany", "csv.writer", "chunk", "memory"], "Memory efficient DB export")
    add_q("coding", diff, "Write an advanced Bash script that uses 'find', 'xargs', and 'tar' to compress all log files older than 30 days and then deletes the originals.", ["find", "-mtime +30", "xargs", "tar", "-czvf", "--remove-files", "rm"], "Log rotation and compression")
    add_q("coding", diff, "Write a Python webhook handler in Flask that accepts a Prometheus alert, extracts the instance IP, and runs an SSH command to restart the service.", ["Flask", "request.json", "paramiko", "subprocess", "restart", "Prometheus"], "Auto-remediation webhook")
    add_q("coding", diff, "Write a Python script using the Kubernetes 'client-python' library to list all pods in 'CrashLoopBackOff' and delete them.", ["kubernetes.client", "list_namespaced_pod", "status", "CrashLoopBackOff", "delete_namespaced_pod"], "Kubernetes API automation")
    add_q("coding", diff, "Write a Python generator function to process a 50GB CSV file without loading it entirely into memory.", ["def", "yield", "with open", "readline", "csv.reader"], "Large file stream processing")
    add_q("coding", diff, "Write a Python script that implements an Exponential Backoff retry decorator for network requests.", ["def retry", "decorator", "time.sleep", "exception", "backoff", "multiplier"], "Resiliency code patterns")
    add_q("splunk", diff, "Write a complex Splunk SPL query using 'join' to correlate access logs with application logs based on a common 'trace_id'.", ["join", "trace_id", "index=access", "index=app"], "Splunk join correlation")
    add_q("splunk", diff, "Write a Splunk SPL query to calculate the 95th and 99th percentile response times for an API endpoint.", ["perc95", "perc99", "stats", "response_time", "by endpoint"], "Splunk percentile statistics")
    add_q("splunk", diff, "Write a Splunk SPL query to detect brute-force login attempts (e.g., > 10 failed logins from the same IP within 5 minutes).", ["stats count", "by ip", "where count > 10", "bin _time span=5m", "status=failed"], "Security incident detection")
    add_q("splunk", diff, "Write a Splunk SPL query using 'transaction' to trace an order from 'CheckoutStarted' to 'PaymentProcessed' and calculate the duration.", ["transaction", "order_id", "startswith", "endswith", "duration"], "Business transaction tracing")
    add_q("splunk", diff, "Write a Splunk SPL query using 'eval' and 'case' to categorize HTTP response codes into 'Success', 'Client Error', and 'Server Error'.", ["eval", "case", "status>=200", "status>=400", "status>=500"], "Custom field categorization")
    add_q("splunk", diff, "Write a Splunk SPL query to compare error rates today against the same day last week.", ["timewrap", "earliest=-7d", "compare", "timechart"], "Historical comparison")
    add_q("splunk", diff, "Write a Splunk SPL query to identify the top 5 longest running database queries from slow query logs.", ["sort -", "duration", "limit=5", "table query, duration"], "Performance bottleneck identification")
    add_q("splunk", diff, "Write a Splunk SPL query to find anomalies in network traffic volume using the 'anomalies' or 'predict' commands.", ["predict", "anomalies", "timechart", "bytes"], "Machine learning SPL")

    # -- GenAI Prompting & Operations (10) --
    add_q("genai_prompt", diff, "Write a detailed prompt for an LLM to generate an Ansible playbook that configures an Nginx reverse proxy with SSL, rate limiting, and Let's Encrypt auto-renewal.", ["ansible", "nginx", "ssl", "rate limit", "let's encrypt", "tasks", "handlers"])
    add_q("genai_prompt", diff, "Write a prompt to instruct an AI to analyze a Java GC (Garbage Collection) log, identify the cause of long pause times, and suggest JVM tuning parameters.", ["GC log", "pause time", "jvm tuning", "G1GC", "heap", "analyze"])
    add_q("genai_prompt", diff, "Write an AI prompt to translate a massive, undocumented 2000-line Perl script into clean, modular Python 3 code with type hints and docstrings.", ["perl", "python", "modular", "type hints", "docstrings", "refactor", "translate"])
    add_q("genai_prompt", diff, "Write an AI prompt to construct an IAM policy in AWS that grants read-only access to S3, but strictly denies access to a bucket named 'financial-data'.", ["IAM", "policy", "JSON", "read-only", "S3", "Deny", "financial-data"])
    add_q("genai_prompt", diff, "Write an AI prompt to design a blameless post-mortem template for a Sev-1 outage, ensuring it captures the timeline, 5-Whys root cause analysis, and action items.", ["blameless", "post-mortem", "Sev-1", "timeline", "5-Whys", "action items"])
    add_q("genai_prompt", diff, "Write an AI prompt to review a Terraform configuration for security vulnerabilities, focusing on open security groups, unencrypted storage, and public buckets.", ["terraform", "security", "vulnerabilities", "S3", "security group", "encryption"])
    add_q("genai_prompt", diff, "Write an AI prompt to generate a synthetic dataset of 10,000 JSON application logs simulating a slow memory leak and eventual OOM crash.", ["synthetic data", "JSON logs", "memory leak", "OOM", "simulate", "dataset"])
    add_q("genai_prompt", diff, "Write an AI prompt to explain the Paxos consensus algorithm to a junior engineer using a simple real-world analogy (e.g., ordering pizza).", ["Paxos", "consensus", "analogy", "explain", "distributed systems"])
    add_q("genai_prompt", diff, "Write an AI prompt to automatically extract and summarize all critical errors and stack traces from a provided 50MB raw text log file.", ["extract", "summarize", "critical errors", "stack trace", "regex", "log file"])
    add_q("genai_prompt", diff, "Write an AI prompt to guide you through a 'Game Day' disaster recovery simulation for a multi-region database failure.", ["Game Day", "disaster recovery", "simulation", "multi-region", "database failure", "RTO", "RPO"])
    add_q("scenario", diff, "An application heavily relying on WebSockets is experiencing connection drops when deploying via a Blue/Green strategy behind a load balancer. How do you maintain persistent connections?", ["websocket", "drain", "sticky session", "load balancer", "connection draining", "upgrade"])
    add_q("scenario", diff, "During a high traffic event, your Redis cache reaches 100% memory usage and starts evicting critical session keys due to its LRU policy. How do you mitigate and redesign?", ["eviction", "LRU", "redis", "ttl", "scale", "memory", "cache miss"])
    add_q("coding", diff, "Write a Python script to interact with the AWS Boto3 API to query all RDS instances and output a warning if any instances do not have Multi-AZ enabled.", ["boto3", "rds", "describe_db_instances", "MultiAZ", "warning"])
    add_q("coding", diff, "Write a generic Bash wrapper script that takes another script as an argument, runs it, captures its exit code, and sends a Slack webhook notification on failure.", ["$1", "$?", "curl", "webhook", "if", "-ne 0", "exit code"])


if __name__ == '__main__':
    generate_associate_questions()
    generate_senior_questions()
    
    # Verify exact counts
    assoc_count = sum(1 for q in Q if q['difficulty'] == 'associate')
    senior_count = sum(1 for q in Q if q['difficulty'] == 'senior')
    
    # We generated exactly 60 Associate and 60 Senior.
    
    assoc_count = sum(1 for q in Q if q['difficulty'] == 'associate')
    senior_count = sum(1 for q in Q if q['difficulty'] == 'senior')
    
    assert assoc_count == 60, f"Expected 60 Associate questions, got {assoc_count}"
    assert senior_count == 60, f"Expected 60 Senior questions, got {senior_count}"
    
    out = r"c:\Users\Lenovo\SRE-Assessment\question_sets\production_support.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(Q, f, indent=2, ensure_ascii=False)

    print(f"Generated {len(Q)} total questions.")
    print(f"Associate Pool: {assoc_count} questions.")
    print(f"Senior Pool: {senior_count} questions.")
    print(f"Saved to: {out}")
