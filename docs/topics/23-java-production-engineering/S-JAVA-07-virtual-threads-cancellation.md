---
id: S-JAVA-07
title: 虚拟线程、资源限流与协作取消
module: java-production-engineering
level: senior
frequency: 5
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "virtual-threads", "concurrency", "cancellation"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.oracle.com/en/java/javase/25/core/virtual-threads.html
  - https://openjdk.org/jeps/491
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/Semaphore.html
---

# 虚拟线程、资源限流与协作取消

## 30 秒版

> 虚拟线程降低等待型任务占用平台线程的成本，不增加数据库连接或 CPU。逐任务创建虚拟线程，同时在稀缺资源前限流，并确保超时、中断和资源归还的路径可验证。

## 与 goroutine 的对应关系

| 关注点 | Java 虚拟线程 | Go goroutine |
|---|---|---|
| 任务形式 | Thread / ExecutorService | go 函数 |
| 等待取消 | 中断与具体 I/O API | context 与具体 I/O API |
| 资源预算 | Semaphore、连接池、准入 | channel/semaphore、连接池、准入 |
| 内存/上下文 | 栈、ThreadLocal、请求对象 | 栈、context、请求对象 |
| 能否自动撤销远程提交 | 不能 | 不能 |

这张表帮助迁移思路，不表示两种调度器或内存模型完全相同。
CPU 密集任务仍争用 CPU；吞吐上限也可能由数据库锁与外部服务决定。

## 一任务一线程，资源另设上限

不要为了复用虚拟线程而建“虚拟线程池”。使用 `newVirtualThreadPerTaskExecutor` 表达任务生命周期；让信号量表达数据库或外部接口的并发预算。

```java
boolean acquired = false;
try {
    if (!budget.tryAcquire(100, TimeUnit.MILLISECONDS)) throw new RejectedExecutionException();
    acquired = true;
    callWithDeadline(); // 下游也必须设置超时
} catch (InterruptedException error) {
    Thread.currentThread().interrupt();
    throw new CancellationException();
} finally {
    if (acquired) budget.release();
}
```

说明片段中的 callWithDeadline 需要由实际 I/O 实现提供。未取得许可时不能 release；否则预算会越用越大。
入口也要有限排队，否则只是在信号量前堆积大量仍然占内存的请求。

## JDK 21 与 25 的版本差异

JDK 21 上，某些 synchronized 内阻塞可能 pin 住载体；JDK 24 的 JEP 491 消除了这类 monitor 同步导致的 pinning。
因此 JDK 25 上不应为了过时的通用建议，把所有 synchronized 机械替换为 ReentrantLock。
native/foreign 调用等限制仍需结合目标 JDK、驱动与实际采样核查。

ThreadLocal 可以工作，但每个虚拟线程都创建重量缓存可能迅速扩大内存占用。它也不会自动把父任务的事务、MDC 与安全身份传播到子任务。

## Spring Boot 中的边界

本例设置 `spring.threads.virtual.enabled=true`，入口有 16 个许可，数据库池为 8。
订单事务只在调用线程内执行；不要在 `@Transactional` 方法内部启动新任务并假定子线程共享当前事务。

启用开关后需要从实际请求线程和 JFR 验证框架使用方式。本文测试只证明并发预算与中断释放语义，未给出虚拟线程相对平台线程的吞吐增幅。

## 深挖问答

**虚拟线程能解决数据库连接耗尽吗？** 不能。它让更多任务低成本地等待，但数据库可处理的并发和锁冲突没有因此改善。

**关掉 ExecutorService 能立即中止任务吗？** 生命周期关闭可能等待任务完成；若任务忽略中断且 I/O 无截止时间，关闭也可能卡住。应用必须设计退出协议。

**迁移中最容易遗漏什么？** ThreadLocal 缓存、隐式共享线程池、native 调用，以及超时后仍在执行的写入。读[Go/Java 协作](S-JAVA-14-go-java-contracts-migration.md)补齐接口语义。

## 可运行证据

测试用 12 个虚拟任务竞争 2 个许可，等待两个任务进入后取消任务，检查最高活跃数、活跃数归零和许可全部归还。该测试在两个目标 JDK 分别执行。

## 来源与版本边界

- [官方资料 1](https://docs.oracle.com/en/java/javase/25/core/virtual-threads.html)
- [官方资料 2](https://openjdk.org/jeps/491)
- [官方资料 3](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/Semaphore.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
