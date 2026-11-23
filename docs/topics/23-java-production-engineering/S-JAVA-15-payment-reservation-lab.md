---
id: S-JAVA-15
title: Java 支付实战：订单、资金预占与故障恢复
module: java-production-engineering
level: senior
frequency: 5
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "payment", "reservation", "outbox", "fault-injection"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html
  - https://www.postgresql.org/docs/17/explicit-locking.html
  - https://www.postgresql.org/docs/17/sql-insert.html
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.net.http/java/net/http/HttpRequest.Builder.html
---

# Java 支付实战：订单、资金预占与故障恢复

## 30 秒版

> 以一个完整本地服务验证支付工程的核心边界：幂等订单、并发预占、单一终态、订单/余额/Outbox 原子提交，以及未知回包和进程崩溃后的恢复。所有金额都是本地 LABUSD 原子单位。

## 运行与组成

```bash
cd examples/java-payment
# 需要完整 JDK 25、Docker、Go、Python 3.10+；Maven 由固定版本 wrapper 提供
export JAVA_HOME=/你的/JDK25/目录
docker pull postgres:17-alpine
python3 verify.py --report /tmp/java-payment/java25.json
```

Java 21 兼容实验只需把 JAVA_HOME 换成目标 JDK 后再运行一次。先读[项目 README](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/java-payment)。
运行器创建专用 PostgreSQL 容器、随机回环端口、随机 token 和临时 SQLite 消费者；结束时关闭本次进程并删除本次容器/卷。
已有 Maven 或 Java 配置不被覆盖，测试不接入外部付款渠道。

| 组件 | 职责 |
|---|---|
| PaymentApi | 契约校验、身份/商户、有限准入 |
| PaymentService | 订单、预占、确认、释放与事件写入 |
| PostgreSQL | 唯一业务键、行锁、条件更新与守恒 CHECK |
| OutboxPublisher | 短事务领取、HTTP 发送、租约确认与有限重试 |
| SQLite 消费者 fixture | Inbox 与本地通知记录原子去重 |
| Go 客户端 | 字符串金额、同键创建/查询与结果未知提示 |

## 状态机与不变量

```mermaid
stateDiagram-v2
    [*] --> RESERVED: 订单与资金预占同时提交
    RESERVED --> CAPTURED: 确认
    RESERVED --> RELEASED: 释放
    CAPTURED --> CAPTURED: 同动作重复返回原事实
    RELEASED --> RELEASED: 同动作重复返回原事实
```

相反终态返回 409；不支持部分确认、部分退款或预占过期。每个商户初始 100 个原子单位。

```text
available + reserved + captured = opening_balance
同一 merchant + idempotencyKey 绑定同一 amount / 固定币种
每次成功状态变化恰好写入一个稳定 eventId
CAPTURED / RELEASED 不能切换为另一个终态
```

本例不是完整复式账本；captured 是示例中的累计确认桶，不代表外部渠道或收款方已经收到资金。
完整账务与对账继续使用[支付与稳定币模块](../18-web3-payments-stablecoin/index.md)。

## 并发与锁顺序

新预占先以唯一约束确认业务键归属，再锁定订单，最后条件更新账户与插入事件。
相同业务键的并发请求收敛到同一 UUID；不同键争用余额时，只有满足 available 条件的更新成功，失败请求整笔回滚。

capture/release 都先锁订单再更新账户，避免同一订单进入两个终态。
本例每次只操作一个账户；多账户转账需要统一账户锁顺序、重新评估死锁与重试，不能直接外推单账户实验。

## 实际验证矩阵

| 组 | 可观察事实 |
|---|---|
| 金额与权限 | 拒绝数字 token/非规范金额；跨商户读写拒绝 |
| 并发幂等 | 8 个同键请求只预占一次、只写一条事件；变参冲突 |
| 防超支 | 两笔 70 竞争 100，只有一笔成功，失败方不留订单 |
| 终态竞争 | capture/release 只有一个成功，同终态重复无新事件 |
| 事务回滚 | Outbox 插入故障后余额、订单和状态一起回滚 |
| 代理与异常 | 自调用、运行时/checked exception 的提交事实对照 |
| 提交回包丢失 | 代理已读到服务成功回包再阻断，查询/同键重试不二次扣减 |
| 消费回包丢失 | SQLite 已提交但无 HTTP receipt，重投只产生一条本地通知 |
| 真进程崩溃 | JVM 在消费者提交后、Outbox 确认前退出；重启租约恢复 |
| 互操作与诊断 | Go 真请求、jcmd/JFR 真采集、SIGTERM 预算退出 |

JUnit 6 项语言/并发测试 + 6 项真实 PostgreSQL 集成测试；harness 另列端到端场景，并拒绝跳过的测试。
通过报告包含 JDK、镜像 ID、代码摘要、测试数量与边界；失败时不保留旧的通过报告。

## 深挖问答

**能直接改为真实支付吗？** 还缺渠道身份、账务流水、对账、限额、密钥、审计、HA、生产迁移及渠道未知结果恢复。本地模型用于学习这些边界。

**是否验证了数据库 COMMIT 连接中断？** 没有；回包实验在服务已提交之后丢失 HTTP 结果，数据库提交协议中断需要独立故障实验。

**搜索到本篇后怎么读源码？** 从 API 到 Service、schema、Outbox，再看 PaymentIT 与 verify.py。每一段状态变化都对应可查的数据库事实。

## 来源与版本边界

- [官方资料 1](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html)
- [官方资料 2](https://www.postgresql.org/docs/17/explicit-locking.html)
- [官方资料 3](https://www.postgresql.org/docs/17/sql-insert.html)
- [官方资料 4](https://docs.oracle.com/en/java/javase/25/docs/api/java.net.http/java/net/http/HttpRequest.Builder.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
