---
id: S-SOLID-14
title: 智能合约实战：资金托管、签名结算与超时退款
module: solidity-contracts
level: senior
frequency: 5
solidity_version: "0.8.30"
reviewed_at: "2026-11-19"
tags: [escrow, settlement, solidity, foundry, invariant, eip712]
status: published
code_refs: [examples/contract-engineering]
sources:
  - https://eips.ethereum.org/EIPS/eip-712
  - https://docs.openzeppelin.com/contracts/5.x/api/utils/cryptography
  - https://docs.soliditylang.org/en/v0.8.30/security-considerations.html
  - https://www.getfoundry.sh/forge/index.html
---

# 智能合约实战：资金托管、签名结算与超时退款

## 30 秒版

> 本项目让原生资产先进入托管，再由付款人签名授权给固定收款人；到期仍未结算时，付款人可以退款。
> 每个 ID 只能进入一个终态，资产始终覆盖未结清本金。管理员可以暂停新业务，却不能替用户改收款人或提走本金。

## 3 分钟版

1. 充值时确定 payer、payee、amount 和 refundAt；不允许复用历史 ID。
2. 任意 relayer 可以提交付款人的结构化签名；合约检查域、nonce、时间和订单字段。
3. 结算、退款都先更新状态再进行转账，并有重入锁；外部收款失败就整笔回滚。

## 10 分钟版：状态机与资产路径

```mermaid
stateDiagram-v2
    [*] --> Funded: deposit 非暂停且参数有效
    Funded --> Released: payer 授权且 now 小于 refundAt
    Funded --> Refunded: payer 调用且 now 大于等于 refundAt
    Released --> [*]
    Refunded --> [*]
```

到达 refundAt 的那个时间点，release 拒绝、refund 允许，避免两个分支在边界同时成立。
这只是链上时间判定，不是现实世界争议处理：付款人不签名时，收款人不能强制获取资金。
项目没有仲裁、交付证明、拆单、多资产或部分退款功能。

### 接口与约束

| 接口 | 语义 |
|---|---|
| `deposit(id, payee, refundAt)` + value | 原生资产充值，记录完整本金负债 |
| `release(authorization, signature)` | 全额结算到原 payee；付款人授权，relayer 不获得资金 |
| `refund(id)` | 原 payer 在到期后全额取回；暂停时仍开放 |
| `invalidateNonce(newNonce)` | 付款人递增自己的授权序号，撤销旧 nonce |
| `pause/unpause` | owner 控制充值与结算入口 |
| `transferOwnership/acceptOwnership` | 两步移交管理员 |
| `getEscrow/releaseDigest/nonces` | 查询订单、待签摘要和当前序号 |

本例使用 EOA 与 ERC-1271 验签，未实现 Permit；资金是原生资产，不是 ERC-20。
所有调用者都可从链上读取订单，不包含隐私或租户访问控制。

### 不变量

```text
累计充值 = 未结清本金 + 累计结算 + 累计退款
实际资产 >= 未结清本金
已结算或已退款的订单不能再付款，也不能重新充值
结算收款人和金额必须等于充值时约定
```

`totalLiability` 是协议账本，`address(this).balance` 是资产事实，二者不能相互替代。
额外进入合约的余额不创建新订单，本例也没有提取额外余额的管理员接口。

## 一键运行

环境：Foundry **1.4.4**（forge/anvil/cast）、Solidity **0.8.30**、Node/npm、Python 3.10+。

```bash
cd examples/contract-engineering
npm ci --ignore-scripts
python3 verify.py --report /tmp/contract-engineering/result.json
```

本机已有固定版本 solc 时，增加 `--solc /本机/solc/绝对路径`。
运行器先检查格式和全部测试，然后启动独立回环端口 Anvil，实际广播部署、充值和退款，
最后核对 receipt、代码、owner、暂停状态、负债与余额。只在全部通过后写出通过报告，退出时关闭本次 Anvil。

## 测试矩阵

| 组 | 验证内容 |
|---|---|
| 正常结算 | 资金只付给绑定 payee；事件包含订单、付款人、收款人、金额与 nonce |
| 签名边界 | 错误签名者、跨链、跨合约、过期、篡改收款人/金额、nonce 撤销 |
| 幂等与终态 | 同一授权不能再次支付；历史 ID 不能重建 |
| 权限与退出 | owner 不能替用户退款；暂停不阻断到期退款；管理员两步移交 |
| 外部调用 | 恶意收款回调不能重入；收款 revert 后订单、nonce、负债都保留 |
| 智能账户 | 执行时读取 ERC-1271 签名有效性，不把一次预验证当永久授权 |
| fuzz | 结算/退款金额守恒；份额往返不创造资产 |
| invariant | 随机充值、结算、退款、撤销与余额外增后的偿付能力和独立流水一致性 |
| 相邻实验 | ERC-4626 捐赠/舍入；独立 UUPS V1→V2 升级 |

默认 fuzz 每项 256 组输入；两项 invariant 各 128 轮、每轮 64 次 handler 调用。
handler 有前置条件导致的空操作，因此调用次数不等于有效结算次数。样本规模可配置，不是安全证明。

## 与 Go、Indexer 和账本的分工

合约决定资金授权和终态；Go 负责编排、提交与未知交易恢复；Indexer 提供 canonical 日志；
账本依据经过业务确认规则的链上事实过账。应以 `(chainId, contract, escrowId)` 标识业务对象，
以 `(blockHash, txHash, logIndex)` 保留事件证据，重组后重新核对 canonical 状态。

本项目通过事件断言说明链下可消费的字段；**没有将新托管合约直接接入现有支付数据库**。
后续接入可复用 [交易执行网关](../19-node-rpc-staking/S-NODE-11-transaction-execution-gateway-lab.md)、
[Indexer 查询](../19-node-rpc-staking/S-NODE-12-indexer-query-data-quality-lab.md) 和
[双分录账本](../18-web3-payments-stablecoin/S-PAY-07-postgresql-double-entry-ledger-lab.md)。
不要把本例链上结算事件直接标成银行清算或法定最终性。

## 排查与工具

- release 失败：按订单状态 → refundAt/deadline → 字段 → nonce → 签名者/域 → 收款回调依次检查。
- 交易超时：保留原交易 hash，先查 receipt、订单终态和 nonce，避免新建订单重复付款。
- 退款失败：核对 payer、时间和接收原生资产能力；合约账户本身拒收时，本例没有改地址提款路径。
- 偿付关系异常：对照 handler 最小序列与实际余额，不通过管理员转账“调平”掩盖根因。

## 架构取舍

本例全额、单资产、直接转账的模型便于推演。Pull payment、允许更换退款接收地址、仲裁和多资产支持
都可能改善部分场景，但会增加授权与状态空间，应针对具体需求分别设计。
每 payer 递增 nonce 简单，却会让并发授权相互竞争；高并发设计见 [签名专题](S-SOLID-10-signature-authorization.md)。

## 深挖问答

1. 为什么不让管理员直接确认结算？→ 本模型的资金授权属于付款人，管理员只负责暂停。
2. 为什么同一业务 ID 不允许退款后复用？→ 避免历史授权、事件和链下幂等键被重新解释。
3. 为什么不吞掉转账失败并保留 Released？→ 资金未付却进入终态会破坏偿付与业务语义。
4. 为什么不直接接上全部支付系统再讲合约？→ 先独立验证资产规则，集成时才容易区分链上约束和编排恢复问题。

## 反模式与证据边界

- 将 owner 能暂停解释成 owner 能转走用户本金。
- 签名只在 API 服务验一次，链上结算不检查 nonce 和收款人。
- 把 Anvil 一次通过表述成主网、真实稳定币或生产安全验收。

证据是本地 EVM 测试与独立 Anvil 部署/充值/退款 harness。
没有外部审计、真实资产、生产多签、跨链兼容、真实钱包前端或新增合约到数据库的完整集成。

[完整运行指南与源码](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/contract-engineering) ·
[项目交付](S-SOLID-09-foundry-project-delivery.md) · [协议会计](S-SOLID-12-protocol-accounting-invariants.md)
