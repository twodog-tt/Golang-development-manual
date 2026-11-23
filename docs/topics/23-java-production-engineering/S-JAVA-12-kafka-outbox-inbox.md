---
id: S-JAVA-12
title: Java 消息接入：Kafka、Outbox 与 Inbox
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "kafka", "outbox", "inbox"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://kafka.apache.org/41/configuration/consumer-configs/
  - https://kafka.apache.org/41/design/design/
  - https://www.postgresql.org/docs/17/sql-select.html
  - https://docs.spring.io/spring-framework/reference/data-access/transaction/programmatic.html
---

# Java 消息接入：Kafka、Outbox 与 Inbox

## 30 秒版

> 本地事务先提交业务与 Outbox，发布器至少一次发送，消费者用 Inbox 与本地副作用原子提交。发送成功与确认落库之间必然存在故障窗口，必须允许重投并验证去重。

## 本例可运行链路

```mermaid
sequenceDiagram
    participant DB as PostgreSQL
    participant P as Java发布器
    participant C as HTTP消费者
    participant I as SQLite Inbox
    P->>DB: 短事务领取事件与lease token
    P->>C: 稳定eventId与原始payload
    C->>I: Inbox + notification 同一事务
    I-->>C: COMMIT
    C-->>P: 2xx 可能丢失
    P->>DB: 按token确认published
```

消费者通过 SQLite 单独持久化，和 Java JVM 不共享内存事实；notification 只是本地通知记录，不是真实邮件或第三方消息。
发布器由 `/internal/dispatch` 手动触发，一次处理一条；没有后台调度器，也没有连接 Kafka broker。

## 领取、重投与毒消息

PostgreSQL `FOR UPDATE SKIP LOCKED` 在短事务中领取，随后提交，HTTP 调用不占行锁。
lease token 作为确认条件，避免旧持有者覆盖新一轮领取的确认。租约到期允许其他发布者接管，因此网络迟缓时仍可能并发重复发送，消费者去重不可省略。

本例租约 2 秒、HTTP 截止 2 秒，强调恢复而不追求性能；生产租约与续约策略应根据延迟分布设计。
4xx 中除 408/429 外视为永久失败并阻塞；其他错误最多尝试 5 次，随后 blocked，等待人工查因与受控恢复。
该次数是实验预算，不是所有渠道都适用的错误分类。

Inbox 用 eventId 唯一约束；同 ID、相同规范 payload 返回成功而不重复创建通知，同 ID、不同 payload 返回冲突。
不要把 eventId 每次重试重新生成，否则去重失效。

## 换成 Kafka 时增加哪些边界

Kafka 客户端版本、broker 版本、group protocol 和框架容器配置必须分别记录。
本篇以 Kafka 4.1 配置文档解释概念，不声称它是最新版本或已在实战中启动。

| 关注点 | Java 消费者需要明确 |
|---|---|
| 线程模型 | KafkaConsumer 的使用遵守客户端线程约束；工作池不能并发随意操作它 |
| offset | 只有业务事实持久化后才能把对应位置当成完成 |
| 分区顺序 | 并行处理可能让同一分区后面的消息先完成，不能提前越过失败消息提交 |
| 活性 | max.poll.interval 与处理耗时/批量配合；心跳配置还受 group.protocol 影响 |
| rebalance | 停止领取、完成/撤回在途工作，并避免旧持有者继续写错误事实 |
| 事务范围 | Kafka 的事务/EOS 不能自动包含任意外部数据库与通知服务 |

把 offset 与数据库事实如何恢复说清楚，比只关闭 enable.auto.commit 更重要。
若使用 Spring Kafka，还要核对容器 ack mode、错误处理与事务配置，而不是直接套用裸客户端的调用顺序。

## 两个实际故障窗口

harness 先让消费者在 SQLite 提交后断开 HTTP 回包，发布器将结果标为未知并重投。
随后让 JVM 在收到消费者 2xx 后、更新 Outbox 之前真实退出；重启后租约释放，仍使用原 eventId 重发，通知数量保持不变。

这证明本地去重链路，不证明跨 Kafka、数据库与外部付款的“全局 exactly once”。

## 深挖问答

**租约能消除重复吗？** 不能。它改善并发分配与崩溃接管；确认丢失、租约超时仍会重复。

**通知表有唯一键就够了吗？** 必须让 Inbox 与本地副作用在同一数据库事务提交；外部发送还需渠道幂等或发送状态机。

**为什么永久错误不无限重试？** 结构或权限错误通常不会自行恢复，无限重试挤占预算并掩盖积压。需要可查询的 blocked 状态、告警和恢复流程。

共享原理见[Kafka 模块](../middleware/kafka/index.md)与[分布式事务](../middleware/distributed/index.md)；本文补充 Java 执行边界和可运行 HTTP 实验。

## 来源与版本边界

- [官方资料 1](https://kafka.apache.org/41/configuration/consumer-configs/)
- [官方资料 2](https://kafka.apache.org/41/design/design/)
- [官方资料 3](https://www.postgresql.org/docs/17/sql-select.html)
- [官方资料 4](https://docs.spring.io/spring-framework/reference/data-access/transaction/programmatic.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
