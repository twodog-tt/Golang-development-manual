---
id: S-JAVA-09
title: Spring 事务：代理、回滚与资金一致性
module: java-production-engineering
level: senior
frequency: 5
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "spring", "transaction", "postgresql"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html
  - https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/tx-propagation.html
  - https://www.postgresql.org/docs/17/transaction-iso.html
---

# Spring 事务：代理、回滚与资金一致性

## 30 秒版

> `@Transactional` 的保障来自真实代理、事务管理器和数据库连接共同参与。订单、余额和 Outbox 要在同一事务提交；异常规则、线程切换与外部调用不能靠注解自动补齐。

## 本例的一次预占

```mermaid
sequenceDiagram
    participant A as API
    participant S as Service代理
    participant P as PostgreSQL
    A->>S: reserve(商户, 业务键, 金额)
    S->>P: BEGIN
    S->>P: 插入唯一业务键 / 锁定已有订单
    S->>P: 条件更新余额
    S->>P: 插入 Outbox
    alt 全部成功
      S->>P: COMMIT
      S-->>A: 返回订单
    else 余额不足或事件写入失败
      S->>P: ROLLBACK
      S-->>A: 返回失败
    end
```

这里的原子范围是一个 PostgreSQL 数据库内的三组表。HTTP 回包、消费者通知、外部付款不在这笔本地事务中。
本例在 READ COMMITTED 下利用唯一约束、行锁和条件更新保护不变量，不把“开启事务”当成并发安全的充分条件。

## 四个最容易误判的边界

| 边界 | 真实行为 | 应怎样验证 |
|---|---|---|
| self-invocation | 通常代理模式下绕过拦截 | 从数据库读取最终事实 |
| checked exception | 默认规则一般不触发回滚 | 对比默认与显式 rollbackFor |
| catch 后吞异常 | 代理可能看到正常返回 | 确认 rollback-only 与提交结果 |
| 新线程 / async | 普通线程绑定事务不自动传播 | 独立核对连接和提交边界 |

框架可以配置全局回滚策略；本例未改默认策略，测试确认 RuntimeException 回滚、checked exception 默认提交与 `rollbackFor=Exception.class` 回滚。升级或业务配置改变后应重跑。

业务错误使用 RuntimeException 使预占失败整体回滚；不要为了返回业务码在事务内部捕获异常并继续提交半成品。
若事务已标记 rollback-only，外层“正常返回”也可能在提交时收到 UnexpectedRollbackException。

## 传播不是分布式事务

REQUIRED 常加入已有事务；REQUIRES_NEW 使用独立事务资源，内层提交不会因外层失败自动撤销。
若每个外层事务占一个连接再等内层连接，连接池容量还可能形成额外等待。

NESTED 的保存点语义取决于事务管理器和资源支持；不能与跨服务补偿互换。
把审计、账务和通知拆成独立事务之前，需要决定哪条记录允许比业务事实更早提交，以及故障后如何对账。

## 实际故障注入

`PaymentIT` 在 Outbox 表安装只用于该隔离库的失败触发器，令事件插入抛 SQL 异常：

- 新预占失败后，订单不存在，余额未减少，也没有新事件。
- 已预占订单 capture 失败后，仍为 RESERVED，reserved 保留，captured 为零。
- 移除触发器后数据库可继续使用。

这比 mock 验证调用顺序更接近事务保证。测试不覆盖连接在 COMMIT 回包期间断开的数据库协议故障；HTTP 回包丢失实验发生在已提交之后，两种未知结果不能混写。

## 深挖问答

**readOnly=true 会阻止所有写操作吗？** 不应把它当权限控制。它是事务/驱动/ORM 可利用的提示，业务授权与数据库权限另行保证。

**超时 5 秒是否保证 5 秒后自动终止所有代码？** 事务超时的具体作用取决于管理器和参与资源；不能替代网络、连接获取及外部 HTTP 截止时间。

**为什么不在事务中发通知？** 网络成功后数据库可能回滚，反过来也可能发生。使用 Outbox 把持久化意图与业务事实一起提交，见[消息接入](S-JAVA-12-kafka-outbox-inbox.md)。

## 来源与版本边界

- [官方资料 1](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/annotations.html)
- [官方资料 2](https://docs.spring.io/spring-framework/reference/data-access/transaction/declarative/tx-propagation.html)
- [官方资料 3](https://www.postgresql.org/docs/17/transaction-iso.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
