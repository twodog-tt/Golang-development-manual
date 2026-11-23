# 知序 · 工程知识库

覆盖 **后端与系统工程、智能合约与协议开发、Web3 基础设施、交易与资金系统、AI 应用与 Agent 工程**（**279 篇正文**）。

新增链上实战阅读顺序：[交易执行网关](topics/19-node-rpc-staking/S-NODE-11-transaction-execution-gateway-lab.md) → [Indexer 查询与数据质量](topics/19-node-rpc-staking/S-NODE-12-indexer-query-data-quality-lab.md) → [DeFi 协议接入](topics/14-dex-cex-engineering/S-EXCH-32-defi-protocol-integration-lab.md)。现已与稳定币支付项目接通：钱包收款 → 索引验证 → 账本 → 冻结 → V2 兑换 → 双资产入账与通知。[端到端运行指南](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/stablecoin-ops/e2e)。仅使用本地合成资产。

Java 开发入口：[16 篇生产工程路线](topics/23-java-production-engineering/index.md) · [订单与资金预占实战](topics/23-java-production-engineering/S-JAVA-15-payment-reservation-lab.md)。

## 站点导航（左侧栏）

| 分组 | 内容 |
|------|------|
| 首页 / 学习路线 / 专题自测 | 入口与能力演练 |
| 方向与优先级 | 角色 P0/P1/P2、知识图谱、纠错审计 |
| **工程专题** | 后端与系统工程 → 智能合约与协议开发 → Web3 基础设施 → 交易与资金系统 → AI 应用与 Agent 工程 |
| 参考资料 | Web3 重点专题、专题总索引、来源、代码映射 |
| 维护工具 | 撰写模板、质量审查 |

本地预览：

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-docs.txt
mkdocs serve
```

量化开发入口：[22 量化交易工程](topics/22-quant-trading-engineering/index.md)，含学习顺序、八个专题和起步练习设计。

## 可运行代码

`basis/` · `gin-example/` · `gorm/` · `examples/senior/` ·
`examples/java-payment/` · `examples/non-evm-sdk/` · `examples/solidity/` · `examples/contract-engineering/`

## 引用与来源

见 [sources.md](./sources.md)。

合约开发入口：[14 篇知识路线](topics/13-solidity-contracts/index.md) · [资金托管实战](topics/13-solidity-contracts/S-SOLID-14-escrow-settlement-lab.md)。
