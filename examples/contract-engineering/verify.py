#!/usr/bin/env python3
"""Run contract tests, then deploy/deposit/refund on a fresh loopback-only Anvil."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import time
from datetime import datetime, timezone
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def run(args: list[str], env: dict | None = None) -> str:
    env = dict(os.environ if env is None else env)
    # Local RPC must bypass workstation HTTP proxies; keep proxy settings for
    # compiler downloads and other non-loopback destinations.
    no_proxy = env.get("no_proxy", env.get("NO_PROXY", ""))
    env["NO_PROXY"] = env["no_proxy"] = no_proxy + ",127.0.0.1,localhost,::1"
    result = subprocess.run(args, cwd=ROOT, env=env, text=True, capture_output=True, timeout=120)
    if result.returncode:
        raise RuntimeError(f"{' '.join(args)} failed:\n{result.stdout}\n{result.stderr}")
    return result.stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solc", help="Optional absolute path to solc 0.8.30")
    parser.add_argument("--report", type=Path, required=True, help="Write pass evidence only after all checks")
    args = parser.parse_args()
    report = args.report.expanduser().resolve()
    report.parent.mkdir(parents=True, exist_ok=True)
    if report.exists():
        report.unlink()  # Never leave an old pass report after a failed run.
    for tool in ("forge", "anvil", "cast"):
        if not shutil.which(tool):
            raise RuntimeError(f"Missing {tool}; install Foundry 1.4.4")
    versions = {tool: run([tool, "--version"]).splitlines()[0] for tool in ("forge", "anvil", "cast")}
    if any(not re.search(r"\b1\.4\.4(?:-|\b)", value) for value in versions.values()):
        raise RuntimeError(f"This lab targets Foundry 1.4.4, got {versions}")
    for package in ("contracts", "contracts-upgradeable"):
        package_file = ROOT / "node_modules/@openzeppelin" / package / "package.json"
        if not package_file.exists() or json.loads(package_file.read_text())["version"] != "5.4.0":
            raise RuntimeError("Run npm ci --ignore-scripts to install the locked OpenZeppelin 5.4.0 libraries")
    compiler = []
    if args.solc:
        solc = str(Path(args.solc).expanduser().resolve())
        versions["solc"] = run([solc, "--version"])
        if not re.search(r"Version: 0\.8\.30\+", versions["solc"]):
            raise RuntimeError("The supplied compiler must be solc 0.8.30")
        compiler = ["--use", solc]

    run(["forge", "fmt", "--check"])
    test_output = run(["forge", "test", *compiler, "-vv"])
    (report.parent / "forge-tests.txt").write_text(test_output + "\n")
    summary = re.search(r"(\d+) tests passed, (\d+) failed, (\d+) skipped", test_output)
    if not summary or summary[2] != "0" or summary[3] != "0" or int(summary[1]) < 29:
        raise RuntimeError("Expected all contract test suites to run without failures or skips")
    campaigns = [{"test": name, "runs": int(runs), "calls": int(calls), "reverts": int(reverts)}
                 for name, runs, calls, reverts in re.findall(
                     r"\[PASS\] (invariant_\w+)\(\) \(runs: (\d+), calls: (\d+), reverts: (\d+)\)", test_output)]
    if len(campaigns) != 2 or any(item["calls"] == 0 or item["reverts"] != 0 for item in campaigns):
        raise RuntimeError("Expected two nonempty invariant campaigns without unexpected reverts")
    artifact = json.loads((ROOT / "out/SettlementEscrow.sol/SettlementEscrow.json").read_text())
    metadata = artifact["metadata"]
    settings = metadata["settings"]
    if not metadata["compiler"]["version"].startswith("0.8.30+") or settings["evmVersion"] != "cancun":
        raise RuntimeError("Built artifact compiler/EVM target differs from the lab configuration")
    if settings["optimizer"] != {"enabled": True, "runs": 200} or settings.get("viaIR", False):
        raise RuntimeError("Built artifact optimizer/via-IR differs from the lab configuration")
    print(f"Contract tests: {summary[1]} passed", flush=True)

    with tempfile.TemporaryDirectory(prefix="knowledge-contract-") as temp:
        temp_path = Path(temp)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        rpc_url = f"http://127.0.0.1:{port}"

        def rpc(method: str, params: list) -> object:
            request = Request(rpc_url, data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
                              headers={"Content-Type": "application/json"})
            with urlopen(request, timeout=5) as response:
                payload = json.load(response)
            if "error" in payload:
                raise RuntimeError(f"{method}: {payload['error']}")
            return payload["result"]

        with (temp_path / "anvil.log").open("w") as log:
            anvil = subprocess.Popen(["anvil", "--host", "127.0.0.1", "--port", str(port), "--chain-id", "31337",
                                      "--hardfork", "cancun", "--silent"], stdout=log, stderr=subprocess.STDOUT)
            try:
                ready = False
                for _ in range(100):
                    if anvil.poll() is not None:
                        raise RuntimeError("The new Anvil process exited before readiness")
                    try:
                        ready = rpc("eth_chainId", []) == "0x7a69"
                        if ready:
                            break
                    except OSError:
                        pass
                    time.sleep(0.05)
                if not ready:
                    raise RuntimeError("Anvil readiness timed out")
                accounts = rpc("eth_accounts", [])
                admin, payer, payee = accounts[:3]
                env = dict(os.environ, ESCROW_ADMIN=admin, FOUNDRY_BROADCAST=str(temp_path / "broadcast"))
                run(["forge", "script", "script/Deploy.s.sol:Deploy", *compiler, "--rpc-url", rpc_url,
                     "--sender", admin, "--unlocked", "--broadcast"], env)
                deployment = json.loads((temp_path / "broadcast/Deploy.s.sol/31337/run-latest.json").read_text())
                creates = [tx for tx in deployment["transactions"] if tx.get("contractName") == "SettlementEscrow"]
                if len(creates) != 1:
                    raise RuntimeError("Expected one SettlementEscrow deployment")
                address = creates[0]["contractAddress"]
                deployment_receipt = rpc("eth_getTransactionReceipt", [creates[0]["hash"]])
                if deployment_receipt["status"] != "0x1":
                    raise RuntimeError("Deployment receipt failed")
                code = rpc("eth_getCode", [address, "latest"])
                if code == "0x":
                    raise RuntimeError("No deployed runtime code")

                def call(signature: str) -> str:
                    return run(["cast", "call", address, signature, "--rpc-url", rpc_url])

                if call("owner()(address)").lower() != admin.lower() or call("paused()(bool)") != "false":
                    raise RuntimeError("Post-deployment owner/pause mismatch")
                if int(call("totalLiability()(uint256)").split()[0]) != 0:
                    raise RuntimeError("Fresh deployment has liabilities")
                block = rpc("eth_getBlockByNumber", ["latest", False])
                refund_at = int(block["timestamp"], 16) + 60
                order_id = "0x" + "00" * 31 + "01"
                deposit = json.loads(run(["cast", "send", address, "deposit(bytes32,address,uint256)", order_id, payee,
                                          str(refund_at), "--value", "1ether", "--from", payer, "--unlocked",
                                          "--rpc-url", rpc_url, "--json"]))
                if deposit["status"] != "0x1" or int(call("totalLiability()(uint256)").split()[0]) != 10**18:
                    raise RuntimeError("Deposit receipt/liability mismatch")
                if int(rpc("eth_getBalance", [address, "latest"]), 16) != 10**18:
                    raise RuntimeError("Deposit did not fund the escrow")
                rpc("evm_setNextBlockTimestamp", [refund_at])
                rpc("evm_mine", [])
                refund = json.loads(run(["cast", "send", address, "refund(bytes32)", order_id, "--from", payer,
                                         "--unlocked", "--rpc-url", rpc_url, "--json"]))
                if refund["status"] != "0x1" or int(call("totalLiability()(uint256)").split()[0]) != 0:
                    raise RuntimeError("Refund receipt/liability mismatch")
                if int(rpc("eth_getBalance", [address, "latest"]), 16) != 0:
                    raise RuntimeError("Refund left escrow assets behind")
                facts = {"chain_id": 31337, "contract": address, "owner": admin,
                         "runtime_keccak256": run(["cast", "keccak", code]),
                         "deployment_tx": deployment_receipt["transactionHash"],
                         "deposit_tx": deposit["transactionHash"], "refund_tx": refund["transactionHash"],
                         "final_liability": 0, "final_balance": 0}
            finally:
                anvil.terminate()
                try:
                    anvil.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    anvil.kill()
                    anvil.wait(timeout=5)

    source_paths = [ROOT / name for name in ("foundry.toml", "package.json", "package-lock.json", "verify.py")]
    source_paths += [path for directory in ("src", "test", "script") for path in (ROOT / directory).rglob("*.sol")]
    evidence = {"result": "passed", "checked_at": datetime.now(timezone.utc).isoformat(), "versions": versions,
                "tests_passed": int(summary[1]), "invariant_campaigns": campaigns,
                "build": {"compiler": metadata["compiler"]["version"], "evm_version": settings["evmVersion"],
                          "optimizer": settings["optimizer"], "via_ir": settings.get("viaIR", False)},
                "anvil": facts, "scope": "Local EVM tests and Anvil deploy/deposit/refund; no production acceptance",
                "source_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                  for path in sorted(source_paths)}}
    report.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n")
    print(f"Anvil deploy/deposit/refund passed. Evidence: {report}", flush=True)


if __name__ == "__main__":
    main()
