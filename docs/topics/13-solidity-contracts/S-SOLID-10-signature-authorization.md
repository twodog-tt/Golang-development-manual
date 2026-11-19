---
id: S-SOLID-10
title: 合约签名授权：EIP-712、Nonce、Permit 与撤销
module: solidity-contracts
level: senior
frequency: 5
solidity_version: "0.8.30"
reviewed_at: "2026-11-19"
tags: [eip712, nonce, permit, erc1271, authorization]
status: published
code_refs: [examples/contract-engineering/src/SettlementEscrow.sol, examples/contract-engineering/test/SettlementEscrow.t.sol]
sources:
  - https://eips.ethereum.org/EIPS/eip-712
  - https://eips.ethereum.org/EIPS/eip-2612
  - https://eips.ethereum.org/EIPS/eip-1271
  - https://docs.openzeppelin.com/contracts/5.x/api/utils/cryptography
---

# 合约签名授权：EIP-712、Nonce、Permit 与撤销

## 30 秒版

> 签名证明某个签名者授权了**明确的业务动作**；它不自动证明动作未过期、未撤销或尚未执行。
> EIP-712 提供结构化编码和域分离，防重放仍由合约状态实现。授权签名、交易签名和 Token Permit 是三种不同职责。

## 3 分钟版

1. 域绑定应用名称、版本、chainId 和 verifyingContract；消息绑定动作、对象、收款人、金额、nonce 与 deadline。
2. 合约在执行时检查授权主体、当前业务状态和 nonce；成功后消费 nonce，失败时整个交易回滚。
3. Relayer 可以代付 Gas，但不能改收款人；智能账户还需要按 ERC-1271 在执行时确认签名有效性。

## 10 分钟版：从授权到一次结算

本例的充值记录已经保存付款人和收款人。付款人签署：

```text
Domain(name="SettlementEscrow", version="1", chainId, verifyingContract)
Release(escrowId, payee, amount, nonce, deadline)
```

消息的类型哈希也包含字段名称、顺序与类型。客户端必须使用同一套定义；字符串地址、
十进制金额文本和 Solidity 原子单位不能混为一谈。嵌套结构或动态字段需要遵守标准编码规则，
不能自行换成一组 `abi.encodePacked` 拼接。

执行路径是：读取订单 → 检查 Funded → 检查时间和业务字段 → 检查当前 nonce → 验签 →
更新 nonce、状态和负债 → 向绑定的 payee 转账。外部调用失败时，nonce、终态、账务和事件一起回滚。

| 约束 | 避免的问题 | 本例验证 |
|---|---|---|
| chainId + verifyingContract | 跨链、跨合约重用 | 两个独立拒绝测试 |
| 类型与业务字段 | 改收款人、改金额、混用动作 | 参数篡改拒绝 |
| nonce + Funded 状态 | 同一授权或订单重复支付 | 重放拒绝与终态不可复用 |
| deadline + refundAt | 旧签名长期有效、结算与退款竞争 | 到期边界测试 |
| 当前签名主体 | 伪造付款人授权 | 错误签名者拒绝 |
| invalidateNonce | 已泄露或过时授权继续执行 | 撤销后拒绝旧签名 |

### Nonce 的并发语义

本例使用**每个 payer 一个递增 nonce**。同一付款人在 nonce=7 时为两笔订单签名，
其中一笔先执行后，另一笔必须重新按 nonce=8 签名。它简单，也会串行化授权消费。

高并发订单可采用订单独立 nonce 或 unordered nonce bitmap，但必须同时定义取消粒度、
重放作用域和存储开销。不要只在后端数据库标记“签名用过”；攻击者可以绕过后端直接调用链上合约。

本例 `invalidateNonce(newNonce)` 必须严格增大；撤销交易生效前，仍可能与已有授权竞争上链。
授权状态判断要依据链上结果，不能将“已发送撤销交易”展示成“已撤销”。

### Permit 与业务授权的区别

ERC-2612 Permit 修改的是 ERC-20 allowance，消息通常绑定 owner、spender、value、nonce 和 deadline。
它不自动创建订单，不证明用户授权了某笔兑换，也不保证交易完全免 Gas。
集成时应考虑 Permit 被其他提交者提前消费后的行为，保留正常 approve 路径，并独立校验业务授权。
本实战托管原生资产，**没有实现 Permit**；此处讲的是扩展 ERC-20 资金入口时的边界。

### 智能账户签名

EOA 可以使用 ECDSA 恢复签名地址；合约钱包的有效性由 ERC-1271 接口判断，不能假定存在对应私钥。
本例通过 OpenZeppelin `SignatureChecker` 分流两种情况；测试钱包先撤销、再恢复授权，
验证同一组签名 bytes 的有效性可以随合约状态变化。这个测试夹具没有生产钱包的权限管理功能。

## 生产场景与排查

保存完整 typed data、签名摘要、签名者、nonce、deadline、chainId、verifyingContract 和业务 ID。
验签失败时，先比较客户端和合约 digest，再检查金额单位、字段顺序、钱包类型和 nonce 是否被其他订单消费。
Relayer 超时应查询订单状态、nonce 和 receipt；不要立即申请一个新业务 ID 再次付款。

## 架构取舍

用户直接提交交易适合简单交互；签名加 Relayer 适合代付 Gas、批量提交或订单簿，但增加授权撤销、
执行顺序和展示一致性成本。不要为“支持签名”而把原本明确的付款交易拆成不受业务约束的泛化执行器。

## 深挖问答

1. 为什么 EIP-712 本身不能防重放？→ 相同有效签名仍可再次被验证，是否允许重复执行要由合约状态决定。
2. 为什么不把提交者也作为收款人？→ Relayer 是传输者；如果收款人取自 msg.sender，签名就可能被抢先提交后盗用。
3. 签名验证成功但转账失败，会损失 nonce 吗？→ 本例整笔 revert，不消费 nonce；若设计为捕获失败继续执行，就要重新定义状态。
4. 为什么不统一调用 ecrecover？→ 合约钱包可能没有对应 EOA 密钥，且需要检查当前合约签名策略。

## 反模式与证据边界

- 只签 amount，不绑定资产、动作、收款人或合约域。
- 用“签名 bytes 没见过”替代 nonce；签名编码与业务授权不是同一身份。
- 将 Permit、SIWE 登录签名和资金结算签名相互替代。

`SettlementEscrow.t.sol` 覆盖 EOA、ERC-1271 夹具、跨域拒绝、撤销、过期和业务篡改。
没有覆盖所有钱包实现、Permit 交易和前端签名展示。

[合约资金实战](S-SOLID-14-escrow-settlement-lab.md) ·
[预测市场签名结算](../14-dex-cex-engineering/S-EXCH-24-prediction-market-clob-eip712-settlement.md) ·
[EIP-712 规范](https://eips.ethereum.org/EIPS/eip-712)
