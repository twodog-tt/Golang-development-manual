# 智能合约开发与资金托管实战

以合约开发为主的独立项目：**充值 → payer 签名授权 → relayer 提交结算；未结算到期后退款**。
另有 ERC-4626 份额会计与独立 UUPS 升级实验。资金合约本身不可升级。

## 运行

需要 Foundry **1.4.4**（forge/anvil/cast）、Solidity **0.8.30**、Node/npm、Python 3.10+。
OpenZeppelin Contracts / Upgradeable 固定 **5.4.0**，配置为 Cancun、optimizer 200、via-IR false。

```bash
cd examples/contract-engineering
npm ci --ignore-scripts
forge fmt --check
forge test -vv
```

一次完成测试与实际本地部署：

```bash
python3 verify.py --report /tmp/contract-engineering/result.json
# 若使用本机已有 solc 0.8.30：
python3 verify.py --solc /本机/solc/绝对路径 --report /tmp/contract-engineering/result.json
```

Forge 首次运行可下载固定编译器；运行器不安装 Foundry 或修改其他项目依赖。
它使用随机回环端口启动自己的 Anvil，仅连接本地 31337，使用 Anvil 公开测试账户的 unlocked 交易，
广播部署、1 个原生币充值、到期退款，检查 receipt、代码、管理员、余额和负债，然后终止本次节点。
不用 Docker、API key 或真实钱包。请勿向该测试环境转入真实资产。

`result.json` 只在整套成功后写出，包含版本、测试数、交易 hash、runtime code hash 和源码 SHA-256；
`forge-tests.txt` 保存测试输出。开始新运行时删除指定路径的旧通过报告，避免失败后读到旧结果。
手工在该路径保存的报告也会被替换。仓库的 `local-verification.json` 是一次记录，以自己的运行结果为准。

## 文件与阅读路线

| 文件 | 重点 |
|---|---|
| `src/SettlementEscrow.sol` | EIP-712、EOA/ERC-1271、nonce 撤销、终态、CEI、重入锁与暂停后退款 |
| `test/SettlementEscrow.t.sol` | 签名跨域、越权、重放、过期、收款失败回滚、回调重入 |
| `test/SettlementEscrow.invariant.t.sol` | handler 流水与未结清订单独立核对，资产覆盖负债 |
| `src/ShareVault.sol` + `test/ShareVault.t.sol` | ERC-4626 虚拟偏移、捐赠、舍入和资产往返 fuzz |
| `src/upgrade/` + `test/Upgrade.t.sol` | 初始化锁、代理原子初始化、升级权限和旧状态保留 |
| `script/Deploy.s.sol` | chainId 门禁与部署后状态检查 |

对应专题：[09 项目交付](../../docs/topics/13-solidity-contracts/S-SOLID-09-foundry-project-delivery.md) →
[10 签名](../../docs/topics/13-solidity-contracts/S-SOLID-10-signature-authorization.md) →
[11 权限](../../docs/topics/13-solidity-contracts/S-SOLID-11-access-control-governance.md) →
[12 协议会计](../../docs/topics/13-solidity-contracts/S-SOLID-12-protocol-accounting-invariants.md) →
[13 升级演练](../../docs/topics/13-solidity-contracts/S-SOLID-13-upgrade-release-rehearsal.md) →
[14 托管实战](../../docs/topics/13-solidity-contracts/S-SOLID-14-escrow-settlement-lab.md)。

## 不变量与权限

- 累计充值 = 当前未结清本金 + 累计结算 + 累计退款。
- 实际余额 >= 未结清本金；额外余额不创建用户债权，本例无提取 surplus 的接口。
- 付款时绑定充值时约定的 payee 与 amount，任意 relayer 不会成为收款人。
- ID 全局唯一且不可复用；每个 payer 的 nonce 递增，撤销不退回旧值。
- owner 可暂停充值和结算，不能转走用户本金；原 payer 到期后仍能退款。
- `now < refundAt` 可结算，`now >= refundAt` 可退款；结算还受签名 deadline 限制。

## 测试覆盖与边界

29 项测试，包含 3 项 fuzz（每项 256 次）和 2 项 invariant（各 128 轮 × 64 个 handler 调用）。
handler 随机调用充值、结算、退款、nonce 撤销及余额增加；前置条件不成立时可能空操作，
不能把所有调用都算成有效资金操作。余额增加通过 cheatcode 建模，不是强制转账 opcode 的兼容测试。

权限治理专题中的生产多签与时间锁是设计说明；此项目未部署该治理体系。
Vault 没有投资策略，只支持测试使用的普通合成 ERC-20；没有收益承诺或特殊 Token 兼容验收。
升级测试只覆盖给定 V1→V2，不能替代任意布局变更的自动验证和历史状态演练。

签名由 payer 授予，payer 不签名时 payee 不能强制获取资金，没有仲裁或交付证明。
直接付款/退款要求接收方能接收原生资产；拒收的合约账户可能无法走该路径，本例没有变更接收地址功能。
每 payer 一个 nonce 会串行化其授权消费；并发签名需要按链上 nonce 重签，或在新设计中引入独立 nonce。

测试覆盖事件字段，未把新合约接入现有 Go 支付数据库。现有网关、Indexer、账本的连接点见专题 14。
本地运行不等于外部审计、主网/真实资产或生产安全验收；静态站点只发布文档，不部署这些合约。
