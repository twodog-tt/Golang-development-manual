---
id: S-SOLID-09
title: Foundry 合约项目：构建、测试、部署与交付
module: solidity-contracts
level: senior
frequency: 5
solidity_version: "0.8.30"
reviewed_at: "2026-11-19"
tags: [solidity, foundry, deployment, reproducible-build]
status: published
code_refs: [examples/contract-engineering]
sources:
  - https://www.getfoundry.sh/forge/index.html
  - https://www.getfoundry.sh/guides/index.html
  - https://docs.soliditylang.org/en/v0.8.30/using-the-compiler.html
---

# Foundry 合约项目：构建、测试、部署与交付

## 30 秒版

> 合约交付的单位是**源码、依赖、编译配置、部署交易与权限状态**的组合。源码相同不保证字节码相同；
> 测试通过也不代表部署到了正确网络、正确地址或正确管理员。本专题从项目结构走到本地部署复核。

## 3 分钟版

1. 固定 Solidity、依赖、optimizer、via-IR 和 EVM target，先确定目标链支持的指令集。
2. 单测验证具体场景，fuzz 验证输入边界，invariant 验证多次操作后的资产与状态性质。
3. 部署前模拟，部署后核对 receipt、runtime code、角色和参数；把这些事实和制品一起记录。

## 10 分钟版：一个可以运行的项目

本仓库的 `examples/contract-engineering/` 包含：

```text
foundry.toml                 solc 0.8.30 / Cancun / optimizer 200 / via-IR false
package.json + package-lock  OpenZeppelin Contracts 与 Upgradeable 5.4.0
src/SettlementEscrow.sol     原生资产托管与 EIP-712 结算
src/ShareVault.sol           ERC-4626 会计示例
src/upgrade/                 独立 UUPS 升级示例
test/                       单测、fuzz、handler 不变量测试
script/Deploy.s.sol          仅允许 chainId 31337 的本地部署脚本
```

`npm` 仅负责锁定 Solidity 库，不引入另一套 JavaScript 合约框架。最小测试接口随项目保存，
测试运行器是 Foundry 1.4.4。依赖安装使用 lockfile，避免每次构建拉取不同库版本。

```bash
cd examples/contract-engineering
npm ci --ignore-scripts
forge fmt --check
forge build
forge test -vv
```

首次运行可能由 Forge 下载固定的 solc。已有本机 0.8.30 编译器时，可以在命令中增加
`--use /本机/solc/绝对路径`；先用 `solc --version` 检查版本，不能用不同编译器冒充相同制品。

### 每种检查解决什么问题

| 检查 | 关注对象 | 本例入口 |
|---|---|---|
| 单元测试 | 权限、时间边界、签名域、失败后的状态回滚 | `SettlementEscrow.t.sol` |
| fuzz | 金额边界和资产守恒 | 两个 Escrow fuzz + Vault round-trip |
| invariant | 多次充值、结算、退款、撤销和余额增加后的整体性质 | `SettlementEscrow.invariant.t.sol` |
| 升级测试 | 代理地址、owner、旧状态、新函数和未授权路径 | `Upgrade.t.sol` |
| 本地部署 | 广播交易后核对代码、管理员和空账本 | `verify.py` |

### 编译配置为什么属于接口

EVM target 可能改变生成的 opcode；optimizer、via-IR 和库版本可能改变执行路径、Gas 与字节码。
因此，生产审批应针对确定的构建制品，而不是只审批某个 Solidity 文件。
本例选 Cancun 是为了与现有本地 Anvil 工程保持一致，不代表所有链都支持同一组指令。

## 生产场景

交付记录至少包含源码 commit、lockfile、工具版本、标准 JSON 编译输入、构造参数、chainId、
部署交易 hash、部署者、runtime code hash、代理与实现地址（若有）、最终角色。
本地脚本固定 31337；真实网络部署需要单独制定签名、审批与权限移交流程，不能只删掉网络检查。

合约验证服务用于让别人复核代码与编译输入。验证成功后仍应确认链上角色、外部依赖地址、
初始化状态和业务参数；“浏览器已验证”本身没有覆盖这些检查。

## 排查与工具

- 编译失败：先核对 solc 和依赖路径，再比较 optimizer、via-IR、EVM target。
- 测试失败：用 `forge test --match-test 测试名 -vvvv` 看调用链、revert 与余额变化。
- 部署后找不到代码：核对 RPC chainId、receipt status、部署地址和查询区块。
- 线上与 CI 字节码不同：核对 metadata、构造参数、链接库以及标准 JSON 输入，不直接重新编译覆盖记录。

## 架构取舍

已有成熟 Hardhat 流程时，可以保持它作为交付入口；本库用 Foundry 统一 Solidity 测试和本地示例，
不需要维护两套会产生不同制品的发布流程。Fork 测试适合验证特定历史状态下的外部协议兼容，
本项目的本地确定性测试无需 RPC；它们也不证明主网协议兼容。

## 深挖问答

1. 为什么不能只提交 ABI？→ ABI 没有字节码、编译输入、网络、权限和部署状态，无法复核真实执行对象。
2. 为什么不把 fork 当作所有测试的入口？→ 外部状态和 RPC 增加不确定性，而且特定历史状态覆盖不了所有业务边界。
3. `forge script` 模拟成功等于广播成功吗？→ 不等于；广播后需要 receipt 与部署后状态检查，期间链状态可能变化。
4. 单测和 invariant 都通过是否可以省审计？→ 不能；属性定义、输入空间和测试模型都可能遗漏真实威胁。

## 反模式

- CI 临时打开 via-IR，部署机沿用另一份配置。
- 用最新依赖重编译历史版本，却仍沿用旧审计结论。
- 把本地部署脚本里的公开测试账户接到真实资产环境。
- 只保留终端“成功”输出，不保存部署交易与部署后事实。

## 证据边界与相关内容

可运行项目：[合约工程实战](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/contract-engineering)。
本地 EVM 测试和 Anvil 部署覆盖本项目配置；没有外部审计、真实资产或跨链兼容验收。

[测试审计基础](S-SOLID-06-testing-audit.md) · [资金托管实战](S-SOLID-14-escrow-settlement-lab.md) ·
[Foundry 官方指南](https://www.getfoundry.sh/guides/index.html)
