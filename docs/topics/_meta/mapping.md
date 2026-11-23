# 专题 ↔ 可运行代码映射

| 文档 ID | 文档 | 代码路径 | 说明 |
|-------|------|----------|------|
| S-JAVA-01 / 05 / 06 / 07 | Java语言与并发 | `examples/java-payment/src/test/` | 金额/集合、发布、线程池、虚拟线程与取消 |
| S-JAVA-04 / 08～16 | [Java支付实战](../23-java-production-engineering/S-JAVA-15-payment-reservation-lab.md) | `examples/java-payment/` | PostgreSQL事务、HTTP故障、持久Inbox、真JVM崩溃、Go客户端与诊断；Kafka/JPA等边界见正文 |
| S-CONC-05, S-CONC-06 | Channel | `basis/channel/main.go` | 无缓冲/有缓冲 channel |
| S-CONC-08, S-CONC-11 | Mutex / WaitGroup | `basis/sync/main.go` | Mutex vs atomic |
| S-CONC-01~04, S-CONC-16 | Goroutine | `basis/goroutine/main.go` | WaitGroup、任务调度 |
| S-CONC-17 | Pipeline | `gin-example/example_28/main.go` | errgroup 多服务 |
| S-MEM-07 | interface | `basis/struct/main.go` | 接口与嵌入 |
| S-MEM-05 | slice | `basis/point/main.go` | 指针与 slice 引用 |
| S-DB-05 | GORM | `gorm/demo/main.go` | 见 [middleware/mysql/S-DB-05](../middleware/mysql/S-DB-05-gorm-pitfalls.md) |
| S-DIST-01～03 | Redis | — | [middleware/redis/](../middleware/redis/index.md) |
| S-DIST-04 | Kafka 消费语义 | — | [middleware/kafka/](../middleware/kafka/index.md) |
| S-KAFKA-01～03 | Kafka 架构/Producer/交易总线 | — | [middleware/kafka/](../middleware/kafka/index.md) |
| S-RMQ-01～04 | RocketMQ | — | [middleware/rocketmq/](../middleware/rocketmq/index.md) |
| S-RAB-01 | RabbitMQ 交易所异步 | — | [middleware/rabbitmq/](../middleware/rabbitmq/index.md) |
| S-ES-01～03 | Elasticsearch | — | [middleware/elasticsearch/](../middleware/elasticsearch/index.md) |
| S-DIST-05 | 分布式事务 | — | [middleware/distributed/](../middleware/distributed/index.md) |
| S-DB-05 | sqlx | `gorm/sqlx/sqlx1/main.go`, `sqlx2/main.go` | 原生 SQL |
| S-NET-03 | Gin 校验 | `gin-example/example_12/main.go` | 自定义 validator |
| S-NET-03 | Gin 绑定 | `gin-example/example_3/main.go` | 嵌套结构体绑定 |
| S-NET-03 | Gin JSON | `gin-example/example_1/main.go` | AsciiJSON |
| S-CODE-01 | LRU | [S-CODE-01](../08-coding-senior/S-CODE-01-concurrent-lru.md) | `examples/senior/lru/` |
| S-CODE-02 | 令牌桶 | [S-CODE-02](../08-coding-senior/S-CODE-02-token-bucket.md) | `examples/senior/ratelimit/` |
| S-CODE-03 | 优雅关闭 | [S-CODE-03](../08-coding-senior/S-CODE-03-graceful-shutdown.md) | `examples/senior/graceful_shutdown/` |
| S-CLOUD-04 | 滚动发布与探针 | [S-CLOUD-04](../09-cloud-native/S-CLOUD-04-rolling-update-probes-pdb.md) | `examples/senior/graceful_shutdown/` |
| S-CLOUD-01～08 | 云原生 K8s/Docker | — | [09-cloud-native/](../09-cloud-native/index.md) |
| S-CODE-04 | errgroup | [S-CODE-04](../08-coding-senior/S-CODE-04-errgroup.md) | `examples/senior/errgroup/` |
| S-CODE-05 | 连接池 | [S-CODE-05](../08-coding-senior/S-CODE-05-connection-pool.md) | `examples/senior/connpool/` |
| S-CODE-06 | Singleflight 缓存 | [S-CODE-06](../08-coding-senior/S-CODE-06-singleflight-cache.md) | `examples/senior/singleflightcache/` |
| S-CODE-07 | 有界批处理 | [S-CODE-07](../08-coding-senior/S-CODE-07-bounded-batch-executor.md) | `examples/senior/batchexec/` |
| S-AI-01～15 | AI 工程 | — | [10-ai-engineering/](../10-ai-engineering/index.md) |
| S-AI-01 | 本地 HTTP/SSE 与未知结果 | [S-AI-01](../10-ai-engineering/S-AI-01-llm-api-integration.md) | `examples/senior/llmclient/` |
| S-AI-02 | 授权词项召回与无证据拒答 | [S-AI-02](../10-ai-engineering/S-AI-02-rag-architecture.md) | `examples/senior/rag/` |
| S-AI-03 / 05 / 09 | 受控工具、授权与人工审批恢复 | [Agent 工作流](../10-ai-engineering/S-AI-09-agent-workflow-hitl-publishing.md) | `examples/senior/agentworkflow/` · `go test -race ./examples/senior/agentworkflow/...` |
| S-AI-04 | Prompt/Context 完整组预算与严格结构化结果 | [S-AI-04](../10-ai-engineering/S-AI-04-prompt-context.md) | `examples/senior/promptcontext/` |
| S-AI-06 | 缓存边界与 attempt 成本 | [S-AI-06](../10-ai-engineering/S-AI-06-llm-observability-cost.md) | `examples/senior/llmops/` |
| S-AI-08 | 多模态上传/ASR/PCM 与语音恢复 | [S-AI-08](../10-ai-engineering/S-AI-08-multimodal-voice.md) | `examples/senior/mediaio/` |
| S-AI-10 | Memory 审批、删除与恢复 | [S-AI-10](../10-ai-engineering/S-AI-10-persona-memory-feedback-governance.md) | `examples/senior/agentmemory/` |
| S-AI-01 / 02 / 06 / 10 | 综合本地演示 | [AI 工程](../10-ai-engineering/index.md) | `go run ./examples/senior/knowledge-demo` |
| S-AI-12 | ERC-8004 本地身份与信任投影 | [S-AI-12](../10-ai-engineering/S-AI-12-erc8004-agent-identity-reputation-validation.md) | `examples/senior/agenttrust/` |
| S-AI-13 | Commerce 请求授权、UNKNOWN与托管恢复 | [S-AI-13](../10-ai-engineering/S-AI-13-x402-erc8183-agent-commerce.md) | `examples/senior/agentcommerce/` |
| S-AI-14 | 开放平台审批、委托/权益与 Launchpad 恢复 | [S-AI-14](../10-ai-engineering/S-AI-14-crypto-agent-open-platform-marketplace-launchpad.md) | `examples/senior/agentplatform/` · Go/Python/TypeScript 向量及独立容器探针 |
| S-AI-07 | MCP Server：stdio/HTTP 授权与恢复 | [S-AI-07](../10-ai-engineering/S-AI-07-mcp-server-go.md) | `examples/senior/mcp/` |
| S-AI-11 | A2A 授权、人工核对与持久恢复 | [S-AI-11](../10-ai-engineering/S-AI-11-mcp-a2a-vendor-neutral-interoperability.md) | `examples/senior/a2a/` |
| S-SOL-01～08 | 解决方案架构 | — | [11-solution-architecture/](../11-solution-architecture/index.md) |
| S-BC-01～13 | 区块链 Web3 | — | [12-blockchain-web3/](../12-blockchain-web3/index.md) |
| S-BC-02 | JSON-RPC 客户端 | [S-BC-02](../12-blockchain-web3/S-BC-02-go-ethereum-rpc.md) | `examples/senior/ethrpc/` |
| S-BC-09 | abigen ERC20 实战 | [S-BC-09](../12-blockchain-web3/S-BC-09-abigen-contract-bindings.md) | `examples/senior/erc20bind/` |
| S-BC-12 | 跨链应用层 Guard | [S-BC-12](../12-blockchain-web3/S-BC-12-cross-chain-message-bridge-security.md) | `examples/senior/bridgeguard/` |
| S-GOENG-01～06 | Go 生产工程 | — | [16-go-production-engineering/](../16-go-production-engineering/index.md) |
| S-WALLET-01～11 | 多链钱包与托管 | — | [17-multichain-wallet/](../17-multichain-wallet/index.md) |
| S-WALLET-02 | Bitcoin Coin Selection | [S-WALLET-02](../17-multichain-wallet/S-WALLET-02-bitcoin-utxo-psbt-fee-bump.md) | `examples/senior/coinselect/` |
| S-WALLET-08 | Solana 离线交易 | [S-WALLET-08](../17-multichain-wallet/S-WALLET-08-solana-go-sdk-transaction.md) | `examples/non-evm-sdk/solana/` |
| S-WALLET-09 | Cosmos DIRECT 签名 | [S-WALLET-09](../17-multichain-wallet/S-WALLET-09-cosmos-go-sdk-sign-mode-direct.md) | `examples/non-evm-sdk/cosmos/` |
| S-WALLET-10 | Aptos BCS 交易 | [S-WALLET-10](../17-multichain-wallet/S-WALLET-10-aptos-go-sdk-bcs-transaction.md) | `examples/non-evm-sdk/aptos/` |
| S-WALLET-11 | Sui 能力与预占 | [S-WALLET-11](../17-multichain-wallet/S-WALLET-11-sui-go-capability-adapter.md) | `examples/non-evm-sdk/sui/` |
| S-PAY-01～06 | Web3 支付与稳定币 | — | [18-web3-payments-stablecoin/](../18-web3-payments-stablecoin/index.md) |
| S-PAY-01 | 支付状态机 | [S-PAY-01](../18-web3-payments-stablecoin/S-PAY-01-payment-state-idempotency-reversal.md) | `examples/senior/paymentstate/` |
| S-NODE-01～12 | 节点、RPC 与 Staking | — | [19-node-rpc-staking/](../19-node-rpc-staking/index.md) |
| S-NODE-02 | Hedged RPC Pool | [S-NODE-02](../19-node-rpc-staking/S-NODE-02-rpc-ha-quorum-hedging-cache.md) | `examples/senior/rpcpool/` |
| S-NODE-07 | Canonical Chain Merge | [S-NODE-07](../19-node-rpc-staking/S-NODE-07-canonical-backfill-realtime-merge.md) | `examples/senior/chainmerge/` |
| S-NODE-09 | 非 EVM 生命周期故障注入 | [S-NODE-09](../19-node-rpc-staking/S-NODE-09-non-evm-online-sdk-fault-injection.md) | `examples/senior/txlifecycle/` |
| S-SOLID-01～08 | Solidity 合约 | — | [13-solidity-contracts/](../13-solidity-contracts/index.md) |
| S-SOLID-02 | 重入防护合约 | [S-SOLID-02](../13-solidity-contracts/S-SOLID-02-security-reentrancy.md) | `examples/solidity/ReentrancyGuard.sol` |
| S-PROTO-01～05 | 协议、共识与安全 | — | [20-protocol-consensus-security/](../20-protocol-consensus-security/index.md) |
| S-SEC-01～04 | Web3 安全工程 | — | [21-security-engineering/](../21-security-engineering/index.md) |
| S-SEC-02 | Signer Fencing | [S-SEC-02](../21-security-engineering/S-SEC-02-key-ceremony-signer-fencing-recovery.md) | `examples/senior/signerfencing/` |
| S-SEC-02 | Durable Fence + HSM/MPC | [S-SEC-02](../21-security-engineering/S-SEC-02-key-ceremony-signer-fencing-recovery.md) | `examples/signer-project/` |
| S-SEC-03 | SBOM/Provenance、例外与最终准入 | [S-SEC-03](../21-security-engineering/S-SEC-03-sbom-provenance-release-admission.md) | `examples/senior/releaseadmission/` |
| S-EXCH-01～32 | DEX / CEX 交易所 | — | [14-dex-cex-engineering/](../14-dex-cex-engineering/index.md) |
| S-EXCH-17 | 确定性撮合引擎 | [S-EXCH-17](../14-dex-cex-engineering/S-EXCH-17-runnable-deterministic-matching-engine.md) | `examples/senior/matchingengine/` |
| S-EXCH-18 | WAL、快照与回放 | [S-EXCH-18](../14-dex-cex-engineering/S-EXCH-18-wal-snapshot-replay.md) | `examples/senior/walreplay/` |
| S-EXCH-19 | 行情 Gap Recovery | [S-EXCH-19](../14-dex-cex-engineering/S-EXCH-19-market-data-sequence-gap-recovery.md) | `examples/senior/marketdatarecovery/` |
| S-EXCH-20 | FIX Session 恢复 | [S-EXCH-20](../14-dex-cex-engineering/S-EXCH-20-fix-session-sequence-recovery.md) | `examples/senior/fixsession/` |
| S-EXCH-21 | STP 自成交防护 | [S-EXCH-21](../14-dex-cex-engineering/S-EXCH-21-self-trade-prevention-surveillance.md) | `examples/senior/matchingengine/` |
| S-EXCH-22 | 集合竞价与 Benchmark | [S-EXCH-22](../14-dex-cex-engineering/S-EXCH-22-call-auction-performance-validation.md) | `examples/senior/callauction/`, `examples/senior/matchingengine/` |
| S-EXCH-28 | 多级代理极差分润 | [S-EXCH-28](../14-dex-cex-engineering/S-EXCH-28-affiliate-tiered-rate-rebate.md) | — |
| S-EXCH-29 | DeFi Staking / LM / Farm | [S-EXCH-29](../14-dex-cex-engineering/S-EXCH-29-defi-staking-liquidity-mining-yield.md) | — |
| S-EXCH-30 | Uniswap V2/V3 协议 | [S-EXCH-30](../14-dex-cex-engineering/S-EXCH-30-uniswap-v2-v3-protocol.md) | — |
| S-EXCH-31 | DEX Tech Lead 白板 | [S-EXCH-31](../14-dex-cex-engineering/S-EXCH-31-dex-tech-lead-whiteboard.md) | — |
| S-MSVC-01～06 | 微服务（交易所场景） | — | [15-microservices-exchange/](../15-microservices-exchange/index.md) |
| — | 算法练习 | `algorithm/lc_*` | LeetCode 参考实现 |
| S-PG-04 | [PostgreSQL 恢复演练：误删、PITR 与 WAL 缺失验证](../middleware/postgresql/S-PG-04-pitr-restore-drill.md) | `examples/postgres-reliability/` | 离线评测门禁 / 真实数据库与 Broker 故障演练，见示例 README |
| S-PAY-07 | [PostgreSQL 双分录账本：并发扣款、冻结冲正与故障验证](../18-web3-payments-stablecoin/S-PAY-07-postgresql-double-entry-ledger-lab.md) | `examples/postgres-reliability/` | 离线评测门禁 / 真实数据库与 Broker 故障演练，见示例 README |
| S-DIST-06 | [Outbox 与 Inbox：真实消息重投和事务故障实战](../middleware/distributed/S-DIST-06-outbox-inbox-fault-lab.md) | `examples/postgres-reliability/` | 离线评测门禁 / 真实数据库与 Broker 故障演练，见示例 README |
| S-AI-15 | [Agent 评测、任务轨迹与发布回归门禁](../10-ai-engineering/S-AI-15-agent-evaluation-release-gates.md) | `examples/senior/agenteval/` | 离线评测门禁 / 真实数据库与 Broker 故障演练，见示例 README |
| S-NODE-11 | [交易执行网关实战：持久签名、Nonce、提价与状态恢复](../19-node-rpc-staking/S-NODE-11-transaction-execution-gateway-lab.md) | `examples/onchain-execution/` | Anvil / Uniswap V2 / PostgreSQL 集成故障验证 |
| S-NODE-12 | [Indexer 查询服务实战：快照游标、数据质量与 Reorg 回放](../19-node-rpc-staking/S-NODE-12-indexer-query-data-quality-lab.md) | `examples/onchain-execution/` | Anvil / Uniswap V2 / PostgreSQL 集成故障验证 |
| S-EXCH-32 | [DeFi 协议接入实战：Uniswap V2 报价、授权、执行与事件核对](../14-dex-cex-engineering/S-EXCH-32-defi-protocol-integration-lab.md) | `examples/onchain-execution/` | Anvil / Uniswap V2 / PostgreSQL 集成故障验证 |
| S-PAY-08～11 / S-NODE-11～12 / S-EXCH-32 | [支付到 DeFi 端到端](../18-web3-payments-stablecoin/S-PAY-08-temporal-money-workflows.md#payment-e2e) | `examples/stablecoin-ops/e2e/` | 独立数据库、实际本地收款与兑换、跨资产过账、重组顺序冲正 |

| S-SOLID-06 / 09～14 | [智能合约开发与托管实战](../13-solidity-contracts/index.md) | `examples/contract-engineering/` | Foundry 单测/fuzz/不变量、EOA/ERC-1271、ERC-4626、UUPS 与 Anvil 部署/充值/退款 |

## 使用方式

1. 阅读 `docs/topics/` 下对应 Markdown。
2. 按上表进入代码目录：`go run .` 或 `go test`。
3. 建议：**先讲清不变量再对照代码**，并补充自己的生产案例。
