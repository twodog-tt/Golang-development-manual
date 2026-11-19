# 13 Solidity 与合约工程

14 篇 | 智能合约与协议开发主线 | [返回专题索引](../../topic-catalog.md)

面向希望独立开发、测试和交付智能合约的工程师。先掌握 Solidity 与资产规则，再完成签名授权、权限治理、协议会计、升级与本地部署。
与 Go 后端、Indexer、账本的分工保留为一条集成路线；不要求先通读全部 Go 专题。

## 基础知识与机制

| ID | 专题 | 学习重点 |
|---|---|---|
| [S-SOLID-01](S-SOLID-01-language-storage.md) | Solidity 语言基础与 storage 布局 | 存储位置、继承与槽位 |
| [S-SOLID-02](S-SOLID-02-security-reentrancy.md) | 合约安全：重入、权限与 OWASP | 威胁模型、外部调用与资产规则 |
| [S-SOLID-03](S-SOLID-03-erc-standards.md) | ERC-20 / 721 / 1155 标准与实现 | 标准接口和特殊资产行为 |
| [S-SOLID-04](S-SOLID-04-upgradeable-proxy.md) | 可升级合约：Proxy / UUPS / 存储槽 | 代理原理和存储兼容 |
| [S-SOLID-05](S-SOLID-05-gas-optimization.md) | Gas 优化与设计模式 | 可测量的成本优化 |
| [S-SOLID-06](S-SOLID-06-testing-audit.md) | Foundry 测试与审计清单 | 单测、fuzz、不变量与审计边界 |
| [S-SOLID-07](S-SOLID-07-defi-patterns.md) | DeFi 合约模式：AMM / Oracle / 闪电贷 | 协议组合、定价与攻击面 |
| [S-SOLID-08](S-SOLID-08-contract-go-boundary.md) | 合约与 Go 后端架构边界 | 链上授权与链下编排 |

## 开发与实战

| ID | 专题 | 配套实现 |
|---|---|---|
| [S-SOLID-09](S-SOLID-09-foundry-project-delivery.md) | Foundry 项目、构建与交付 | 固定依赖、配置、部署脚本与 Anvil harness |
| [S-SOLID-10](S-SOLID-10-signature-authorization.md) | 签名授权、Nonce、Permit 与撤销 | EIP-712、EOA/ERC-1271、跨域与重放拒绝 |
| [S-SOLID-11](S-SOLID-11-access-control-governance.md) | 角色、多签、时间锁与应急退出 | owner 两步移交、暂停后退款；多签与时间锁为设计说明 |
| [S-SOLID-12](S-SOLID-12-protocol-accounting-invariants.md) | 托管负债、ERC-4626 与舍入 | Vault 捐赠/舍入、资产往返 fuzz、托管不变量 |
| [S-SOLID-13](S-SOLID-13-upgrade-release-rehearsal.md) | 初始化、升级与发布复核 | 独立 UUPS V1→V2、权限与旧状态保留 |
| [S-SOLID-14](S-SOLID-14-escrow-settlement-lab.md) | 资金托管、签名结算与超时退款 | 完整合约、29 项测试与本地部署/充值/退款 |

## 推荐阅读路线

- **首次开发合约**：01 → 03 → 09 → 10 → 11 → 14；遇到攻击与测试问题时回读 02 / 06。
- **协议与安全深入**：02 → 06 → 07 → 12 → 04 → 13 → 05。
- **后端接入合约**：08 → 10 → 14 → [ABI 与事件](../12-blockchain-web3/S-BC-04-contract-abi-events.md) → [Indexer](../19-node-rpc-staking/S-NODE-12-indexer-query-data-quality-lab.md)。

### 运行项目

```bash
cd examples/contract-engineering
npm ci --ignore-scripts
python3 verify.py --report /tmp/contract-engineering/result.json
```

需要 Foundry 1.4.4、Solidity 0.8.30、Node/npm、Python 3.10+。详细运行与证据边界见
[项目 README](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/contract-engineering)。
本地测试、模拟钱包和部署记录不代表真实资产、外部审计或生产验收。

## 协议阅读与跨领域关系

合约实现、状态、数学和安全约束属于本领域；交易执行、清算对账和协议接入属于交易与资金系统。
现有协议文章保留原 ID 和路径，通过本路线引用：

- [Uniswap V2/V3](../14-dex-cex-engineering/S-EXCH-30-uniswap-v2-v3-protocol.md)：池子、份额、价格与流动性。
- [质押与流动性激励](../14-dex-cex-engineering/S-EXCH-29-defi-staking-liquidity-mining-yield.md)：rewardPerToken 与奖励会计。
- [预测市场签名结算](../14-dex-cex-engineering/S-EXCH-24-prediction-market-clob-eip712-settlement.md)：订单、取消与链上交割。
- [钱包与托管](../17-multichain-wallet/index.md)：用户钱包、签名基础设施与恢复。
- [支付与账本](../18-web3-payments-stablecoin/index.md)：链上事实到业务账务的映射。

后续非 EVM 程序开发可在该一级领域增加模块；当前 Solana/Move 内容仍为钱包接入视角，未声称已有完整链上程序开发教程。
