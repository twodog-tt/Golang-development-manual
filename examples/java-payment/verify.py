#!/usr/bin/env python3
"""Isolated real-PostgreSQL/JVM lab. No production database or payment provider."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import hmac
from http.client import HTTPException
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent


def run(args, *, env=None, capture=False, timeout=300):
    return subprocess.run(args, cwd=ROOT, env=env, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None, timeout=timeout)


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def http(url, token, body=None, method=None, timeout=5):
    data = None if body is None else json.dumps(body).encode()
    request = Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.status, json.load(response)
    except HTTPError as error:
        return error.code, json.load(error)


class Receiver(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, db, token):
        self.db, self.token = db, token
        self.drop_once = True
        self.lock = threading.Lock()
        with sqlite3.connect(db) as conn:
            conn.executescript("""
                CREATE TABLE inbox(event_id TEXT PRIMARY KEY,payload TEXT NOT NULL,deliveries INTEGER NOT NULL);
                CREATE TABLE notifications(event_id TEXT PRIMARY KEY REFERENCES inbox(event_id));
            """)
        super().__init__(("127.0.0.1", 0), ReceiverHandler)


class ReceiverHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if not hmac.compare_digest(self.headers.get("X-Lab-Key", ""), self.server.token):
            self.send_error(401)
            return
        size = int(self.headers.get("Content-Length", "0"))
        if size < 1 or size > 8192:
            self.send_error(413)
            return
        value = json.loads(self.rfile.read(size))
        payload = json.dumps(value, sort_keys=True, separators=(",", ":"))
        with sqlite3.connect(self.server.db, timeout=5) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute("SELECT payload FROM inbox WHERE event_id=?", (value["eventId"],)).fetchone()
            if existing and existing[0] != payload:
                conn.rollback()
                self.send_error(409)
                return
            if existing:
                conn.execute("UPDATE inbox SET deliveries=deliveries+1 WHERE event_id=?", (value["eventId"],))
            else:
                conn.execute("INSERT INTO inbox VALUES (?,?,1)", (value["eventId"], payload))
                conn.execute("INSERT INTO notifications VALUES (?)", (value["eventId"],))
            conn.commit()
        with self.server.lock:
            drop = self.server.drop_once
            self.server.drop_once = False
        if drop:
            # Receiver has durably committed; publisher cannot know that from this lost receipt.
            self.close_connection = True
            self.connection.shutdown(socket.SHUT_RDWR)
            return
        data = b'{"accepted":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def junit_counts():
    result = {}
    for directory, expected in (("surefire-reports", "LanguageConcurrencyTest"), ("failsafe-reports", "PaymentIT")):
        files = list((ROOT / "target" / directory).glob("TEST-*.xml"))
        require(any(expected in path.name for path in files), "Missing required test suite " + expected)
        for path in files:
            suite = ET.parse(path).getroot()
            require(all(int(suite.get(key, "0")) == 0 for key in ("errors", "failures", "skipped")),
                    "JUnit failures or skipped tests: " + path.name)
            result[suite.get("name")] = int(suite.get("tests", "0"))
    return result


def source_digest():
    digest = hashlib.sha256()
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if (not path.is_file() or any(part in {"target", ".run", "__pycache__"} for part in relative.parts)
                or path.suffix == ".json" or path.name == "README.md"):
            continue
        digest.update(str(relative).encode() + b"\0" + path.read_bytes())
    return digest.hexdigest()


def verify(args):
    report = Path(args.report).resolve()
    report.unlink(missing_ok=True)
    java_home = Path(args.java_home or os.environ.get("JAVA_HOME", "")).resolve()
    java = java_home / "bin/java"
    require(java.is_file(), "Set --java-home or JAVA_HOME to a complete JDK 21 or 25")
    version = run([str(java), "-version"], capture=True).stderr.splitlines()[0]
    major = int(version.split('"')[1].split(".")[0])
    require(major in (21, 25), "Use the documented JDK 21/25 verification matrix")
    for command in ("docker", "go"):
        require(shutil.which(command), "Missing command: " + command)
    image = "postgres:17-alpine"
    image_id = run(["docker", "image", "inspect", image, "--format", "{{.Id}}"], capture=True).stdout.strip()
    env = dict(os.environ, JAVA_HOME=str(java_home), PATH=str(java_home / "bin") + os.pathsep + os.environ["PATH"])
    # Let the selected Go executable locate its matching standard library.
    env.pop("GOROOT", None)
    env.update(LAB_DB_USER="java_lab", LAB_DB_PASSWORD=secrets.token_urlsafe(24),
               LAB_TOKEN_ALPHA=secrets.token_urlsafe(24), LAB_TOKEN_BETA=secrets.token_urlsafe(24),
               LAB_INTERNAL_TOKEN=secrets.token_urlsafe(24), LAB_CONSUMER_TOKEN=secrets.token_urlsafe(24))
    # Password is inherited through environment, never printed or passed as a command-line value.
    env.update(POSTGRES_USER=env["LAB_DB_USER"], POSTGRES_PASSWORD=env["LAB_DB_PASSWORD"], POSTGRES_DB="java_lab_test")
    container = "knowledge-java-" + secrets.token_hex(6)
    process = None
    receiver = None
    receiver_thread = None
    container_created = False
    checks = []
    diagnostic_sizes = {}
    test_counts = {}
    with tempfile.TemporaryDirectory(prefix="knowledge-java-") as temporary:
        temp = Path(temporary)
        log = (temp / "java.log").open("w")

        def sql(query, db="java_lab_orders"):
            return run(["docker", "exec", container, "psql", "-U", "java_lab", "-d", db,
                        "-X", "-A", "-t", "-v", "ON_ERROR_STOP=1", "-c", query], capture=True).stdout.strip()

        def stop_java():
            nonlocal process
            if process and process.poll() is None:
                process.terminate()
                try:
                    process.wait(12)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(5)
                    raise AssertionError("JVM failed to terminate within graceful shutdown budget")
                require(process.returncode in (0, 143, -15), "Unexpected graceful shutdown exit")

        def start_java(crash=False):
            nonlocal process
            port = free_port()
            app_env = dict(env, LAB_PORT=str(port), LAB_ALLOW_FAULTS=str(crash).lower(),
                           LAB_CRASH_AFTER_ACCEPT=str(crash).lower())
            process = subprocess.Popen([str(java), "-Xms64m", "-Xmx256m", "-XX:NativeMemoryTracking=summary",
                                        "-jar", "target/java-payment-1.0.0.jar"], cwd=ROOT, env=app_env,
                                       stdout=log, stderr=subprocess.STDOUT)
            base = f"http://127.0.0.1:{port}"
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                require(process.poll() is None, "JVM exited during startup; inspect application configuration")
                try:
                    status, body = http(base + "/actuator/health", "unused", timeout=1)
                    if status == 200 and body["status"] == "UP":
                        return base
                except (OSError, ValueError):
                    pass
                time.sleep(.15)
            raise AssertionError("JVM health timeout")

        try:
            run(["docker", "run", "-d", "--name", container, "--label", "knowledge.java.lab=true",
                 "-p", "127.0.0.1::5432", "-e", "POSTGRES_USER", "-e", "POSTGRES_PASSWORD", "-e", "POSTGRES_DB", image],
                env=env, capture=True)
            container_created = True
            deadline = time.monotonic() + 30
            while True:
                ready = subprocess.run(["docker", "exec", container, "pg_isready", "-h", "127.0.0.1", "-U", "java_lab"],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if ready.returncode == 0:
                    break
                require(time.monotonic() < deadline, "PostgreSQL readiness timeout")
                time.sleep(.2)
            port = json.loads(run(["docker", "inspect", container], capture=True).stdout)[0]["NetworkSettings"]["Ports"]["5432/tcp"][0]["HostPort"]
            env["LAB_TEST_JDBC_URL"] = f"jdbc:postgresql://127.0.0.1:{port}/java_lab_test"
            env["LAB_JDBC_URL"] = f"jdbc:postgresql://127.0.0.1:{port}/java_lab_orders"
            sql("CREATE DATABASE java_lab_orders", "java_lab_test")
            # Clean prevents stale reports from falsely satisfying the evidence gate.
            run(["./mvnw", "-B", "-ntp", "clean", "verify", "-Pintegration"], env=env, timeout=600)
            test_counts = junit_counts()
            checks.append("unit_and_real_postgresql_integration_no_skips")
            receiver = Receiver(temp / "inbox.sqlite", env["LAB_CONSUMER_TOKEN"])
            receiver_thread = threading.Thread(target=receiver.serve_forever, daemon=True)
            receiver_thread.start()
            env["LAB_CONSUMER_URL"] = f"http://127.0.0.1:{receiver.server_port}/events"
            base = start_java()
            alpha, beta, admin = (env[key] for key in ("LAB_TOKEN_ALPHA", "LAB_TOKEN_BETA", "LAB_INTERNAL_TOKEN"))

            def call(path, body=None, token=alpha, method=None):
                return http(base + path, token, body, method)

            require(call("/account", token="bad")[0] == 401, "Missing authentication enforcement")
            for bad in (1, "0", "1.00", "01", "1e2", "1000000000000000001"):
                require(call("/payments", {"idempotencyKey": "invalid", "amount": bad})[0] == 422, "Noncanonical amount accepted")
            require(call("/payments", {"idempotencyKey": "x", "amount": "1", "merchant": "beta"})[0] == 422,
                    "Unknown merchant override field accepted")
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                responses = list(pool.map(lambda _: call("/payments", {"idempotencyKey": "same", "amount": "30"}), range(8)))
            require(all(status == 200 for status, _ in responses), "Duplicate HTTP reservation failed")
            ids = {body["id"] for _, body in responses}
            require(len(ids) == 1 and call("/account")[1]["available"] == "70", "HTTP duplicate changed balance")
            payment_id = ids.pop()
            require(call("/payments", {"idempotencyKey": "same", "amount": "31"})[0] == 409, "Changed intent accepted")
            require(call("/payments/" + payment_id, token=beta)[0] == 404, "Cross-merchant read")
            require(call("/payments/" + payment_id + "/capture", token=beta, method="POST")[0] == 404, "Cross-merchant mutation")
            require(call("/internal/dispatch", method="POST")[0] == 401, "Merchant invoked internal publisher")
            checks.append("http_canonical_amount_auth_tenant_and_concurrent_idempotency")

            # A proxy receives the committed upstream response, then loses it before the caller can see it.
            committed, unblock = threading.Event(), threading.Event()
            class CommitTimeout(BaseHTTPRequestHandler):
                def log_message(self, *a): pass
                def do_POST(self):
                    body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                    status, value = call("/payments", body)
                    require(status == 200, "Upstream reservation did not commit")
                    committed.set()
                    unblock.wait(5)
                    self.close_connection = True
            proxy = ThreadingHTTPServer(("127.0.0.1", 0), CommitTimeout)
            thread = threading.Thread(target=proxy.serve_forever, daemon=True); thread.start()
            try:
                try:
                    http(f"http://127.0.0.1:{proxy.server_port}/payments", alpha,
                         {"idempotencyKey": "lost-reply", "amount": "20"}, timeout=.5)
                    raise AssertionError("Expected caller timeout")
                except (TimeoutError, socket.timeout):
                    pass
                require(committed.wait(3), "Proxy never observed committed upstream response")
            finally:
                unblock.set(); proxy.shutdown(); proxy.server_close(); thread.join(3)
            original = call("/payments/by-key?key=lost-reply")[1]
            replay = call("/payments", {"idempotencyKey": "lost-reply", "amount": "20"})[1]
            require(original["id"] == replay["id"] and call("/account")[1]["available"] == "50", "Lost reply caused duplicate debit")
            checks.append("committed_order_response_timeout_query_and_same_key_recovery")

            # First consumer receipt is deliberately lost, so the same durable event must be delivered again.
            first = call("/internal/dispatch", token=admin, method="POST")[1]
            require(first["failed"] == 1, "Consumer lost receipt was not observed as unknown result")
            for _ in range(10):
                if int(sql("SELECT count(*) FROM lab_outbox WHERE published_at IS NULL")) == 0: break
                call("/internal/dispatch", token=admin, method="POST")
            require(int(sql("SELECT count(*) FROM lab_outbox WHERE published_at IS NULL")) == 0, "Outbox did not drain")
            with sqlite3.connect(receiver.db) as conn:
                require(conn.execute("SELECT max(deliveries) FROM inbox").fetchone()[0] >= 2, "Event not redelivered")
                require(conn.execute("SELECT count(*) FROM notifications").fetchone()[0] == 2, "Consumer duplicated local effect")
                stored = json.loads(conn.execute("SELECT payload FROM inbox LIMIT 1").fetchone()[0])
            changed = dict(stored, amount="999")
            request = Request(env["LAB_CONSUMER_URL"], data=json.dumps(changed).encode(),
                              headers={"X-Lab-Key": env["LAB_CONSUMER_TOKEN"]}, method="POST")
            try:
                urlopen(request, timeout=3)
                raise AssertionError("Inbox allowed changed payload for same event")
            except HTTPError as error:
                require(error.code == 409, "Wrong conflict response")
            checks.append("durable_inbox_lost_receipt_redelivery_payload_conflict_and_single_effect")

            call("/payments", {"idempotencyKey": "crash-window", "amount": "10"})
            stop_java(); base = start_java(crash=True)
            try:
                call("/internal/dispatch", token=admin, method="POST")
                raise AssertionError("Expected real JVM death")
            except (OSError, HTTPException):
                pass
            require(process.wait(8) == 86, "Crash injection did not terminate JVM at the intended window")
            require(int(sql("SELECT count(*) FROM lab_outbox WHERE published_at IS NULL")) == 1, "Crash lost pending event")
            base = start_java()
            deadline = time.monotonic() + 8
            while int(sql("SELECT count(*) FROM lab_outbox WHERE published_at IS NULL")):
                require(time.monotonic() < deadline, "Lease recovery timeout")
                call("/internal/dispatch", token=admin, method="POST"); time.sleep(.1)
            with sqlite3.connect(receiver.db) as conn:
                require(conn.execute("SELECT count(*) FROM notifications").fetchone()[0] == 3, "Crash recovery duplicated notification")
                require(conn.execute("SELECT count(*) FROM inbox WHERE deliveries>=2").fetchone()[0] >= 2, "Crash event was not retried")
            require(call("/account")[1]["available"] == "40", "Restart changed reserved funds")
            checks.append("real_jvm_crash_after_consumer_commit_and_lease_recovery")

            go_env = dict(env, PAYMENT_TOKEN=beta)
            created = json.loads(run(["go", "run", "./client", "-base-url", base, "-key", "go-client", "-amount", "15"], env=go_env, capture=True).stdout)
            queried = json.loads(run(["go", "run", "./client", "-base-url", base, "-key", "go-client", "-query"], env=go_env, capture=True).stdout)
            require(created["id"] == queried["id"] and created["amount"] == "15", "Go/Java contract disagreement")
            require(call("/account", token=beta)[1]["available"] == "85", "Go request account mismatch")
            checks.append("real_go_client_create_and_query_string_amount_contract")

            for name, command in (("threads", ["Thread.print", "-l"]), ("native_memory", ["VM.native_memory", "summary"])):
                result = run([str(java_home / "bin/jcmd"), str(process.pid), *command], capture=True)
                diagnostic_sizes[name] = len(result.stdout.encode())
                require(diagnostic_sizes[name] > 100, "Empty diagnostic capture")
            recording = temp / "payment.jfr"
            run([str(java_home / "bin/jcmd"), str(process.pid), "JFR.start", "name=knowledge", "settings=profile"], capture=True)
            call("/account")
            run([str(java_home / "bin/jcmd"), str(process.pid), "JFR.stop", "name=knowledge", "filename=" + str(recording)], capture=True)
            diagnostic_sizes["jfr"] = recording.stat().st_size
            require(diagnostic_sizes["jfr"] > 1000, "Empty JFR recording")
            require(sql("SELECT bool_and(available+reserved+captured=opening_balance) FROM lab_accounts") == "t", "Conservation invariant broken")
            require(sql("""
                SELECT bool_and(a.reserved=COALESCE(p.reserved,0) AND a.captured=COALESCE(p.captured,0))
                FROM lab_accounts a LEFT JOIN (
                  SELECT merchant,sum(amount) FILTER (WHERE state='RESERVED') AS reserved,
                         sum(amount) FILTER (WHERE state='CAPTURED') AS captured
                  FROM lab_payments GROUP BY merchant
                ) p USING (merchant)
                """) == "t", "Account buckets disagree with independent order aggregation")
            checks.extend(["real_jcmd_thread_nmt_and_jfr_capture", "account_conservation_after_fault_recovery"])
            stop_java(); checks.append("sigterm_process_shutdown_within_budget")
        except Exception:
            log.flush()
            (ROOT / ".run").mkdir(exist_ok=True)
            shutil.copyfile(temp / "java.log", ROOT / ".run/last-failed-java.log")
            raise
        finally:
            try:
                stop_java()
            finally:
                log.close()
                if receiver:
                    receiver.shutdown(); receiver.server_close(); receiver_thread.join(3)
                if container_created:
                    run(["docker", "rm", "-f", "-v", container], capture=True, timeout=30)
    result = dict(status="passed", java=version, compile_release=21, spring_boot="4.2.0",
                  postgres_image=image, postgres_image_id=image_id, source_sha256=source_digest(),
                  junit=test_counts, scenarios=checks, diagnostic_bytes=diagnostic_sizes,
                  cleanup="own JVM, receiver and PostgreSQL container/volume removed",
                  boundaries=["Local LABUSD model; no payment provider or external funds", "HTTP Outbox fixture; no Kafka broker",
                              "SQLite notifications are local effects, not email delivery", "SIGTERM check does not simulate an orchestrator rolling update"])
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": "passed", "java": major, "junit_tests": sum(test_counts.values()), "scenarios": len(checks), "report": str(report)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java-home")
    parser.add_argument("--report", required=True)
    verify(parser.parse_args())
