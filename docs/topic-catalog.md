# 专题索引

> 全库 **279 篇**。首页、侧栏和本页统一按五个工程领域组织；难度与学习顺序见各模块路线。

> [概念地图](maps/index.md) · [学习路线](learning-path-senior.md) · [领域能力与证据](topics/_meta/role-priority-matrix.md)

<!-- 领域表由 scripts/generate_nav_pages.py 从 navigation.yaml + topics.yaml 生成。 -->

## 后端与系统工程（149 篇）

Go、Java、网络、数据库、分布式系统与云原生，构建可恢复的生产系统。

| 模块 | 篇数 | 入口 |
|------|------|------|
| 01 并发与运行时 | 20 | [阅读](topics/01-runtime-concurrency/index.md) |
| 02 内存与 GC | 15 | [阅读](topics/02-memory-gc/index.md) |
| 16 Go 生产工程 | 6 | [阅读](topics/16-go-production-engineering/index.md) |
| 23 Java 语言与生产工程 | 16 | [阅读](topics/23-java-production-engineering/index.md) |
| 08 编码练习 | 7 | [阅读](topics/08-coding-senior/index.md) |
| 06 网络与服务治理 | 7 | [阅读](topics/06-network-governance/index.md) |
| 中间件与数据库 | 28 | [阅读](topics/middleware/index.md) |
| 03 系统设计 | 21 | [阅读](topics/03-system-design/index.md) |
| 09 云原生 | 10 | [阅读](topics/09-cloud-native/index.md) |
| 11 解决方案架构 | 8 | [阅读](topics/11-solution-architecture/index.md) |
| 15 微服务（交易所场景） | 6 | [阅读](topics/15-microservices-exchange/index.md) |
| 07 工程与领导力 | 5 | [阅读](topics/07-engineering-leadership/index.md) |

## 智能合约与协议开发（14 篇）

Solidity、资产规则、签名权限、协议会计与安全测试，完成合约开发和交付。

| 模块 | 篇数 | 入口 |
|------|------|------|
| 13 Solidity 与合约工程 | 14 | [阅读](topics/13-solidity-contracts/index.md) |

## Web3 基础设施（50 篇）

多链钱包、托管签名、节点、RPC、Indexer 与共识，提供可靠的链上连接。

| 模块 | 篇数 | 入口 |
|------|------|------|
| 12 区块链与 Web3 | 17 | [阅读](topics/12-blockchain-web3/index.md) |
| 17 多链钱包与托管 | 12 | [阅读](topics/17-multichain-wallet/index.md) |
| 19 节点、RPC 与 Staking | 12 | [阅读](topics/19-node-rpc-staking/index.md) |
| 20 协议、共识与安全 | 5 | [阅读](topics/20-protocol-consensus-security/index.md) |
| 21 Web3 安全工程 | 4 | [阅读](topics/21-security-engineering/index.md) |

## 交易与资金系统（51 篇）

交易所、量化执行、支付、账本与清结算，贯通交易和资金生命周期。

| 模块 | 篇数 | 入口 |
|------|------|------|
| 14 DEX / CEX 交易所工程 | 32 | [阅读](topics/14-dex-cex-engineering/index.md) |
| 18 Web3 支付与稳定币 | 11 | [阅读](topics/18-web3-payments-stablecoin/index.md) |
| 22 量化交易工程 | 8 | [阅读](topics/22-quant-trading-engineering/index.md) |

## AI 应用与 Agent 工程（15 篇）

模型接入、RAG、工作流、Memory、互操作与评测，构建受控的 AI 应用。

| 模块 | 篇数 | 入口 |
|------|------|------|
| 10 AI 工程与编程 | 15 | [阅读](topics/10-ai-engineering/index.md) |

每篇文章只有一个主归属。Uniswap、质押与预测市场的既有专题保留在交易所模块；合约路线通过链接引用，新增实现与测试专题归入智能合约领域。

## 领域阅读入口

1. **后端与系统工程**：[Go 语言与生产工程](topics/16-go-production-engineering/index.md) · [Java 语言与生产工程](topics/23-java-production-engineering/index.md) · [网络、数据库与中间件](topics/middleware/index.md) · [系统设计与架构](topics/03-system-design/index.md) · [云原生与交付](topics/09-cloud-native/index.md)。
2. **智能合约与协议开发**：[Solidity 与合约开发路线](topics/13-solidity-contracts/index.md) · [Foundry 项目与交付](topics/13-solidity-contracts/S-SOLID-09-foundry-project-delivery.md) · [签名授权与防重放](topics/13-solidity-contracts/S-SOLID-10-signature-authorization.md) · [资金托管与结算实战](topics/13-solidity-contracts/S-SOLID-14-escrow-settlement-lab.md)。
3. **Web3 基础设施**：[区块链与 EVM 基础](topics/12-blockchain-web3/index.md) · [多链钱包与托管签名](topics/17-multichain-wallet/index.md) · [节点、RPC 与 Indexer](topics/19-node-rpc-staking/index.md) · [共识与安全工程](topics/20-protocol-consensus-security/index.md)。
4. **交易与资金系统**：[CEX、DEX 与预测市场](topics/14-dex-cex-engineering/index.md) · [支付与稳定币](topics/18-web3-payments-stablecoin/index.md) · [量化交易工程](topics/22-quant-trading-engineering/index.md) · [资金链路概念地图](maps/exchange-funds.md)。
5. **AI 应用与 Agent 工程**：[AI 应用与 Agent 架构](topics/10-ai-engineering/index.md) · [工作流与人工审批](topics/10-ai-engineering/S-AI-09-agent-workflow-hitl-publishing.md) · [MCP 与 A2A 互操作](topics/10-ai-engineering/S-AI-11-mcp-a2a-vendor-neutral-interoperability.md) · [评测与发布门禁](topics/10-ai-engineering/S-AI-15-agent-evaluation-release-gates.md)。

完整顺序见 [学习路线](learning-path-senior.md) 与各模块入口；跨领域依赖见 [领域知识图谱](topics/_meta/p0-knowledge-graph.md)。

## 高频 Top 10

1. [S-CONC-01 GMP](topics/01-runtime-concurrency/S-CONC-01-gmp-overview.md)
2. [S-CONC-05 Channel](topics/01-runtime-concurrency/S-CONC-05-channel.md)
3. [S-CONC-12 Context](topics/01-runtime-concurrency/S-CONC-12-context.md)
4. [S-CONC-13 goroutine 泄漏](topics/01-runtime-concurrency/S-CONC-13-goroutine-leak.md)
5. [S-MEM-01 三色标记 GC](topics/02-memory-gc/S-MEM-01-tri-color-gc.md)
6. [S-MEM-04 逃逸分析](topics/02-memory-gc/S-MEM-04-escape-analysis.md)
7. [S-ARCH-02 秒杀](topics/03-system-design/S-ARCH-02-seckill.md)
8. [S-ARCH-04 幂等](topics/03-system-design/S-ARCH-04-idempotency.md)
9. [S-ARCH-06 缓存三大问题](topics/03-system-design/S-ARCH-06-cache-failure-modes.md)
10. [S-ARCH-10 MQ 语义](topics/03-system-design/S-ARCH-10-mq-semantics.md)

专题元数据：[topics.yaml](topics/_meta/topics.yaml)
