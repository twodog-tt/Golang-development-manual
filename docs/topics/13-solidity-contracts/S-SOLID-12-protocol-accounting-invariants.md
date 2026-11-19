---
id: S-SOLID-12
title: 协议会计与不变量：托管负债、ERC-4626 与舍入
module: solidity-contracts
level: senior
frequency: 5
solidity_version: "0.8.30"
reviewed_at: "2026-11-19"
tags: [erc4626, accounting, rounding, invariant, defi]
status: published
code_refs: [examples/contract-engineering/src/ShareVault.sol, examples/contract-engineering/test/ShareVault.t.sol, examples/contract-engineering/test/SettlementEscrow.invariant.t.sol]
sources:
  - https://eips.ethereum.org/EIPS/eip-4626
  - https://docs.openzeppelin.com/contracts/5.x/erc4626
  - https://docs.openzeppelin.com/contracts/5.x/api/token/erc20
  - https://www.getfoundry.sh/guides/index.html
---

# 协议会计与不变量：托管负债、ERC-4626 与舍入

## 30 秒版

> 合约余额不是用户账本。托管协议要保证资产覆盖未结清负债；份额协议还要定义资产和份额的兑换规则、舍入方向与损失承担。
> 不变量测试应针对这些经济性质，而不是仅重复函数内部计算。

## 3 分钟版

1. 先区分资产、负债、份额和已支付金额，再决定哪些来自链上余额，哪些来自协议状态。
2. 每次状态转换都能解释资金去了哪里；直接转入的捐赠不得凭空创建用户债权。
3. 整数除法会造成损失或偏置，舍入方向必须保护协议偿付能力并与公开接口语义一致。

## 10 分钟版：两种不同的会计模型

### 模型一：固定本金托管

本例仅托管原生资产，没有收益、手续费和份额：

```text
累计充值 = 当前 Funded 订单金额之和 + 累计结算 + 累计退款
合约资产余额 >= 当前 Funded 订单金额之和
```

第二条使用大于等于。外部可以造成未走 deposit 的余额增加；这种余额不是新订单，也不自动产生任何用户索取权。
示例无 surplus 提取接口，因此多余余额可能留在合约内。增加 rescue 功能前，必须明确它只能触及何种资产以及如何保护负债。

handler 测试独立累计成功的充值、结算和退款，再遍历订单计算未结清本金，最后与实际余额比较。
捐赠动作使用 `vm.deal` 模拟余额外增；它没有真实执行强制转入交易，不应当成相关 opcode 的兼容测试。

### 模型二：ERC-4626 份额

假设忽略手续费、虚拟偏移和舍入，存量 assets=A、shares=S，充值 a 的基础直觉是：

```text
mintedShares ≈ a × S / A
redeemedAssets ≈ s × A / S
```

这只是帮助理解比例，不是可以直接上线的公式。空仓、直接捐赠、整数截断和极小额充值都会改变风险。
本项目的 `ShareVault` 继承固定版本 OpenZeppelin ERC-4626，并将 share decimals offset 设为 6，
沿用其虚拟资产/份额与舍入实现；没有投资策略或承诺收益。

| 操作 | 用户指定 | 输出/成本的舍入方向 |
|---|---|---|
| deposit | 存入的 assets | 得到的 shares 向下 |
| mint | 要得到的 shares | 需支付的 assets 向上 |
| withdraw | 要取出的 assets | 需销毁的 shares 向上 |
| redeem | 要销毁的 shares | 得到的 assets 向下 |

`convertToShares` 的向下估算不能直接替代 `previewWithdraw`。实际生产还需考虑费用、限额、
暂停和可提取流动性；preview 不是排队期间价格不会变化的承诺。

### 捐赠与首存攻击

考虑朴素实现：攻击者先存 1 单位，再直接捐赠 1000 单位。若 S=1、A=1001，
后来用户存 100 单位按 `floor(100×1/1001)` 可能得到 0 份额。
攻击的关键是兑换比例和截断，而不只是某个外部调用顺序。

本例测试“首存 1、捐赠 1000、后续存 100”时受害者仍得到非零份额，并检查该场景中攻击者不能取回超过其投入的资产。
虚拟偏移提高攻击成本，但这组测试没有穷尽所有参数、资产行为和协议组合。
客户端仍应设置可接受的最少份额/最少资产约束；标准 Vault 接口本身没有替你提供完整的交易滑点参数。

## 生产场景

借贷、质押奖励和收益金库都需要分别建模本金、收益、坏账、协议费用和可提取资金。
例如质押奖励通常用累计每份奖励和用户检查点避免遍历全部用户；增减本金前需要先结算旧份额奖励，
不能让新加入本金分享已经产生的历史奖励。已有机制详解见 [质押与流动性激励](../14-dex-cex-engineering/S-EXCH-29-defi-staking-liquidity-mining-yield.md)。

ERC-20 还存在 fee-on-transfer、rebasing、冻结和回调等行为。`SafeERC20` 处理调用返回值，不保证业务收到的数量等于参数。
本项目 Vault 测试使用普通合成 ERC-20，没有声称支持这些特殊资产。

## 排查与工具

- 记录资产原子单位、share decimals、总资产、总份额、实际余额差与当前负债。
- 用 1 原子单位、空仓、极大存量、小额操作和捐赠后的操作检查舍入。
- 不变量失败时保留最小调用序列，先定位第一个破坏会计关系的操作。
- 检查 handler 是否一直提前返回；“没有 revert”不代表随机序列执行了有效业务。

## 架构取舍

固定金额托管不需要份额模型；引入 ERC-4626 会增加用户没有要求的兑换语义。
有收益或损失共担需求时，份额模型才有价值。不要用数据库里可以调平的思路处理链上已经兑现的份额错误。

## 深挖问答

1. 为什么托管余额不能要求严格等于负债？→ 未经过业务入口的余额增加不代表新增债权。
2. 为什么不所有除法都向下？→ withdraw 的成本也向下会少烧份额，造成剩余持有人承担损失。
3. 为什么 ERC-4626 测试不证明整个收益协议安全？→ 标准份额会计没有覆盖投资策略、外部仓位、预言机和流动性。
4. 为什么不直接按每次充值更新所有用户收益？→ 成本随用户数增加且可能无法执行，应采用可验证的累计会计。

## 反模式与证据边界

- 把合约 `balance` 当作用户本金总额，接受捐赠后为用户重复记账。
- 仅检查资产没有减少，遗漏用户份额被截断到零。
- 用 happy path 的几个金额替代 fuzz 与多步状态测试。

本项目包含份额往返 fuzz、捐赠与舍入测试，以及托管 handler 不变量测试。
没有借贷策略、真实收益、特殊 Token 支持和经济审计结论。

[合约实战](S-SOLID-14-escrow-settlement-lab.md) · [ERC-4626 规范](https://eips.ethereum.org/EIPS/eip-4626) ·
[OpenZeppelin 份额安全说明](https://docs.openzeppelin.com/contracts/5.x/erc4626)
