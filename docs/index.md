# 知序 · 工程知识库

面向真实工程问题的开源知识沉淀，共 **279 篇正文**，并配套可运行示例。
首页、侧栏与专题索引统一按五个领域组织，各领域可以独立进入：

1. **后端与系统工程** — Go、Java、网络、数据库、分布式系统与云原生，构建可恢复的生产系统。
2. **智能合约与协议开发** — Solidity、资产规则、签名权限、协议会计与安全测试，完成合约开发和交付。
3. **Web3 基础设施** — 多链钱包、托管签名、节点、RPC、Indexer 与共识，提供可靠的链上连接。
4. **交易与资金系统** — 交易所、量化执行、支付、账本与清结算，贯通交易和资金生命周期。
5. **AI 应用与 Agent 工程** — 模型接入、RAG、工作流、Memory、互操作与评测，构建受控的 AI 应用。

!!! tip "查什么 · 学什么 · 练什么"

    | 你想… | 入口 |
    |--------|------|
    | **先建立领域心智模型** | [概念地图](maps/index.md)（钱包 / Indexer / 资金 / Agent / [易混点](maps/confusion-cards.md)） |
    | **查**专题与原文 | [专题总索引](topic-catalog.md) · 左侧导航 · 站内搜索 |
    | **学**一条工程路线 | [五个领域入口](topic-catalog.md) · [Java 开发](topics/23-java-production-engineering/index.md) · [智能合约开发](topics/13-solidity-contracts/index.md) · [完整学习路线](learning-path-senior.md) |
    | **练**可运行证据 | 下方「可验证项目证据」· [`examples/`](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples) |

    **DEX 协议综合演练**（可选深挖）：
    [S-EXCH-31 白板](topics/14-dex-cex-engineering/S-EXCH-31-dex-tech-lead-whiteboard.md) →
    [S-EXCH-30 Uniswap V2/V3](topics/14-dex-cex-engineering/S-EXCH-30-uniswap-v2-v3-protocol.md) →
    [S-EXCH-29 Staking/Farm](topics/14-dex-cex-engineering/S-EXCH-29-defi-staking-liquidity-mining-yield.md)

!!! note "辅助导航（可选）"

    [① 领域能力优先级与证据标签](topics/_meta/role-priority-matrix.md) →
    [② 18 个高频锚点](high-frequency-roadmap.md) →
    [③ 领域知识图谱](topics/_meta/p0-knowledge-graph.md) →
    [④ 专题自测](topic-quiz.md)

> **图表操作**：正文中的架构图和时序图支持点击全屏、滚轮或双指缩放、拖拽、重置、
> 新标签打开与复制 Mermaid 源码。

新增链上实战阅读顺序：[交易执行网关](topics/19-node-rpc-staking/S-NODE-11-transaction-execution-gateway-lab.md) → [Indexer 查询与数据质量](topics/19-node-rpc-staking/S-NODE-12-indexer-query-data-quality-lab.md) → [DeFi 协议接入](topics/14-dex-cex-engineering/S-EXCH-32-defi-protocol-integration-lab.md)。现已与稳定币支付项目接通：钱包收款 → 索引验证 → 账本 → 冻结 → V2 兑换 → 双资产入账与通知。[端到端运行指南](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/stablecoin-ops/e2e)。仅使用本地合成资产。

## 1. 按工程领域浏览

| 工程领域 | 内容与入口 | 篇数 |
|---|---|---:|
| **后端与系统工程** | [Go 语言与生产工程](topics/16-go-production-engineering/index.md) · [Java 语言与生产工程](topics/23-java-production-engineering/index.md) · [网络、数据库与中间件](topics/middleware/index.md) · [系统设计与架构](topics/03-system-design/index.md) | 149 |
| **智能合约与协议开发** | [Solidity 与合约开发路线](topics/13-solidity-contracts/index.md) · [Foundry 项目与交付](topics/13-solidity-contracts/S-SOLID-09-foundry-project-delivery.md) · [签名授权与防重放](topics/13-solidity-contracts/S-SOLID-10-signature-authorization.md) | 14 |
| **Web3 基础设施** | [区块链与 EVM 基础](topics/12-blockchain-web3/index.md) · [多链钱包与托管签名](topics/17-multichain-wallet/index.md) · [节点、RPC 与 Indexer](topics/19-node-rpc-staking/index.md) | 50 |
| **交易与资金系统** | [CEX、DEX 与预测市场](topics/14-dex-cex-engineering/index.md) · [支付与稳定币](topics/18-web3-payments-stablecoin/index.md) · [量化交易工程](topics/22-quant-trading-engineering/index.md) | 51 |
| **AI 应用与 Agent 工程** | [AI 应用与 Agent 架构](topics/10-ai-engineering/index.md) · [工作流与人工审批](topics/10-ai-engineering/S-AI-09-agent-workflow-hitl-publishing.md) · [MCP 与 A2A 互操作](topics/10-ai-engineering/S-AI-11-mcp-a2a-vendor-neutral-interoperability.md) | 15 |

每篇正文保留一个主归属，跨领域通过相关链接和学习路线互相引用；语言、难度与学习顺序不作为一级分类。

## 2. 怎么用这座知识库

| 步骤 | 动作 | 完成标准 |
|------|------|----------|
| **1. 定场景** | 从五个工程领域选一个主入口 | 能说清要解决的工程问题 |
| **2. 读不变量** | 先看 30 秒版 / 要点卡与反模式 | 能讲结论、边界与常见误区 |
| **3. 跟证据** | 对照 `code_refs`、测试或 harness | 分清 explanation / test / harness 等级 |
| **4. 串链路** | 把模块收成端到端架构（事实源、状态机、失败模式） | 能画出权威数据源与恢复路径 |
| **5. 回补缺口** | 项目复盘或自测后只补暴露的洞 | 避免平均通读全库 |

辅助：[学习路线](learning-path-senior.md) ·
[18 个高频锚点](high-frequency-roadmap.md) ·
[技术纠错审计](topics/_meta/technical-corrections-audit.md) ·
[专题自测](topic-quiz.md)

## 3. 可验证项目证据

| 项目证据 | 知识入口 | 仓库实现 | 当前证据边界 |
|----------|----------|----------|--------------|
| Java 订单与资金预占 | [16 篇 Java 路线](topics/23-java-production-engineering/index.md) · [支付实战](topics/23-java-production-engineering/S-JAVA-15-payment-reservation-lab.md) | [java-payment](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/java-payment) | 12 项 JUnit、真实 PostgreSQL、回包丢失、持久 Inbox、JVM 崩溃恢复、Go 客户端与 JFR；本地 LABUSD，无真实渠道或 Kafka broker |
| 智能合约开发与交付 | [合约开发路线](topics/13-solidity-contracts/index.md) · [资金托管实战](topics/13-solidity-contracts/S-SOLID-14-escrow-settlement-lab.md) | [contract-engineering](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/contract-engineering) | 本地单测/fuzz/不变量、ERC-4626、独立 UUPS 与 Anvil 部署/充值/退款；无真实资产或外部审计验收 |
| 支付到 DeFi 端到端 | [交易网关](topics/19-node-rpc-staking/S-NODE-11-transaction-execution-gateway-lab.md) · [Indexer 查询](topics/19-node-rpc-staking/S-NODE-12-indexer-query-data-quality-lab.md) · [DeFi 接入](topics/14-dex-cex-engineering/S-EXCH-32-defi-protocol-integration-lab.md) | [onchain-execution](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/onchain-execution) | 接通 SIWE/钱包付款、Temporal、冻结与双资产账本、索引证据和通知；12 组端到端故障验证；另有 5 组人工核对/签名账户恢复验证 |
| 稳定币支付与资金运营 | [流程](topics/18-web3-payments-stablecoin/S-PAY-08-temporal-money-workflows.md) · [钱包身份](topics/18-web3-payments-stablecoin/S-PAY-09-wallet-auth-siwe.md) · [SDK 联调](topics/18-web3-payments-stablecoin/S-PAY-10-go-typescript-web3-integration.md) · [渠道运营](topics/18-web3-payments-stablecoin/S-PAY-11-stablecoin-channel-operations.md) | [stablecoin-ops](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/stablecoin-ops) | 本地 PostgreSQL/Temporal、模拟渠道、进程中断与版本回放；不接真实资金 |
| Agent 评测与资金可靠性 | [Agent 门禁](topics/10-ai-engineering/S-AI-15-agent-evaluation-release-gates.md) · [账本实战](topics/18-web3-payments-stablecoin/S-PAY-07-postgresql-double-entry-ledger-lab.md) · [Outbox/Inbox](topics/middleware/distributed/S-DIST-06-outbox-inbox-fault-lab.md) · [PITR](topics/middleware/postgresql/S-PG-04-pitr-restore-drill.md) | [统一验证脚本](https://github.com/twodog-tt/Golang-development-manual/blob/master/scripts/verify_reliability_examples.sh) | 离线轨迹门禁 + PostgreSQL/Redis 故障演练；不代表模型质量或生产验收 |
| 确定性撮合与崩溃恢复 | [撮合引擎](topics/14-dex-cex-engineering/S-EXCH-17-runnable-deterministic-matching-engine.md) · [WAL 回放](topics/14-dex-cex-engineering/S-EXCH-18-wal-snapshot-replay.md) | [matchingengine](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/senior/matchingengine) · [walreplay](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/senior/walreplay) | `deterministic_test`：证明确定性语义与恢复测试，不冒充生产性能 |
| 多副本 Signer Fence 与签名后端 | [Key Ceremony 与 Fencing](topics/21-security-engineering/S-SEC-02-key-ceremony-signer-fencing-recovery.md) | [signer-project](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/signer-project) | `integration_harness`：覆盖 etcd、PKCS#11/SoftHSM、跨进程 FROST；不等于真实硬件验收 |
| 四条非 EVM 链 Adapter | [多链钱包专题](topics/17-multichain-wallet/index.md) | [Solana/Cosmos/Aptos/Sui](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/non-evm-sdk) | `integration_harness`：覆盖 fixture、故障与兼容门禁；testnet/localnet 不等于生产 |
| Launchpad / DEX 链路 | [Web3 全栈](topics/14-dex-cex-engineering/S-EXCH-14-web3-exchange-fullstack-architecture.md) · [DEX 协议白板](topics/14-dex-cex-engineering/S-EXCH-31-dex-tech-lead-whiteboard.md) | [EVM 合约绑定示例](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/senior/erc20bind) | `illustrative_artifact`：讲 Indexer、Reorg、协议边界；不声称复现完整生产 DEX |

证据标签约束对外表达：有代码 ≠ 生产验收，SoftHSM ≠ 真实 HSM，
localnet/testnet ≠ 主网兼容。完整定义见
[领域能力优先级与证据标签](topics/_meta/role-priority-matrix.md)。

[工作流/HITL](topics/10-ai-engineering/S-AI-09-agent-workflow-hitl-publishing.md) 与
[Persona/Memory](topics/10-ai-engineering/S-AI-10-persona-memory-feedback-governance.md)
目前是结构化设计依据，不应表述成「仓库已复现完整生产 Agent 平台」。

## 4. 专题索引

| 工程领域 | 内容与入口 | 篇数 |
|---|---|---:|
| **后端与系统工程** | [Go 语言与生产工程](topics/16-go-production-engineering/index.md) · [Java 语言与生产工程](topics/23-java-production-engineering/index.md) · [网络、数据库与中间件](topics/middleware/index.md) · [系统设计与架构](topics/03-system-design/index.md) | 149 |
| **智能合约与协议开发** | [Solidity 与合约开发路线](topics/13-solidity-contracts/index.md) · [Foundry 项目与交付](topics/13-solidity-contracts/S-SOLID-09-foundry-project-delivery.md) · [签名授权与防重放](topics/13-solidity-contracts/S-SOLID-10-signature-authorization.md) | 14 |
| **Web3 基础设施** | [区块链与 EVM 基础](topics/12-blockchain-web3/index.md) · [多链钱包与托管签名](topics/17-multichain-wallet/index.md) · [节点、RPC 与 Indexer](topics/19-node-rpc-staking/index.md) | 50 |
| **交易与资金系统** | [CEX、DEX 与预测市场](topics/14-dex-cex-engineering/index.md) · [支付与稳定币](topics/18-web3-payments-stablecoin/index.md) · [量化交易工程](topics/22-quant-trading-engineering/index.md) | 51 |
| **AI 应用与 Agent 工程** | [AI 应用与 Agent 架构](topics/10-ai-engineering/index.md) · [工作流与人工审批](topics/10-ai-engineering/S-AI-09-agent-workflow-hitl-publishing.md) · [MCP 与 A2A 互操作](topics/10-ai-engineering/S-AI-11-mcp-a2a-vendor-neutral-interoperability.md) | 15 |

左侧导航按领域与模块查阅，正文标题、文章 ID 和既有 URL 保持稳定。

## 5. 中间件速查

| 类型 | 篇数 | 重点 |
|------|-----:|------|
| [MySQL + GORM](topics/middleware/mysql/index.md) | 7 | 索引、MVCC、复杂 SQL、资金表与锁 |
| [PostgreSQL](topics/middleware/postgresql/index.md) | 4 | VACUUM/索引、SSI/锁、WAL/HA/pgx |
| [Redis](topics/middleware/redis/index.md) | 3 | 集群、分布式锁、热点 Key |
| [Kafka](topics/middleware/kafka/index.md) | 4 | 架构、Producer 与消费语义 |
| [RocketMQ](topics/middleware/rocketmq/index.md) | 4 | 架构、事务/顺序/延迟与排障 |
| [Elasticsearch](topics/middleware/elasticsearch/index.md) | 3 | 倒排索引、DSL 与数据同步 |
| [分布式事务](topics/middleware/distributed/index.md) | 2 | TCC / Saga、Outbox/Inbox 故障实战 |

## 资料、索引与维护

- [概念地图](maps/index.md)
- [专题总索引](topic-catalog.md)
- [专题元数据 YAML](topics/_meta/topics.yaml)
- [领域能力优先级与证据标签](topics/_meta/role-priority-matrix.md)
- [代码映射](topics/_meta/mapping.md)
- [引用来源](sources.md)
