---
id: S-JAVA-06
title: 线程池、CompletableFuture 与截止时间
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "executors", "completablefuture", "timeout"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/CompletableFuture.html
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/Future.html
---

# 线程池、CompletableFuture 与截止时间

## 30 秒版

> 线程池管理执行资源，队列管理等待，Future 管理结果。等待超时不代表任务停止；给每层设置有界预算，并把取消传递到真正执行 I/O 的组件。

## 用一个容量模型分析

```text
到达请求 → 准入 → 有限队列 → 执行线程 → 连接池 → 下游
              拒绝/超时         连接获取超时    I/O 截止时间
```

只给 `future.get` 加超时，可能让调用方返回后任务继续占用连接。只增加线程数，会让更多线程一起等待数据库。需要同时观测排队时间与执行时间。

| 选择 | 适合 | 必须明确 |
|---|---|---|
| 有界 ThreadPoolExecutor | 平台线程与有限排队 | 核心/最大线程、队列、拒绝策略 |
| 虚拟线程逐任务执行器 | 大量等待型任务 | 下游资源信号量与总截止时间 |
| commonPool | 短小计算组合 | 避免不可控阻塞影响共享执行资源 |
| 定时执行器 | 调度触发 | 任务异常、重叠与积压策略 |

```java
var executor = new ThreadPoolExecutor(
    4, 8, 30, TimeUnit.SECONDS,
    new ArrayBlockingQueue<>(32),
    new ThreadPoolExecutor.AbortPolicy());
```

这是预算示意，不是推荐的通用参数。无界队列可能让 maximumPoolSize 失去预期作用，内存与等待时间持续增长。
CallerRunsPolicy 会把工作转移到提交线程；如果提交线程是网络事件循环，后果可能是阻塞整条入口。

## CompletableFuture 的三个边界

无显式 Executor 的 async 组合通常使用共享执行资源；非 async 的 continuation 可能由完成任务的线程执行。
因此在 `thenApply` 中做阻塞数据库访问，会把结果处理链变成不可见的执行边界。

`get(timeout)` 只限制调用方等待；`orTimeout` 让 future 异常完成，但底层供应者可能还在运行。
`CompletableFuture.cancel(true)` 不像某些由 ExecutorService 返回的 Future 那样控制实际运行线程。
即使发出了线程中断，任务也要在可中断等待、轮询标记或可取消 I/O 中合作退出。

多个任务组合还要定义失败后其他任务是否继续、部分结果是否有效、谁关闭资源。`allOf` 只表达结果组合，不自动建立所有子任务的业务取消策略。

## 截止时间要留出收尾预算

例如入口允许 3 秒，连接获取、SQL、外部 HTTP 与序列化不能各自都消费完整的 3 秒。
沿调用链传递剩余时间，给回滚和写响应保留余量。上游取消后，已经提交的数据库事务也不能当成自动撤销。

支付写入超时进入“结果未知”，先按同一个业务键查询；本例用真实代理丢弃提交回包验证这一点，见[支付实战](S-JAVA-15-payment-reservation-lab.md)。

## 深挖问答

**怎么知道拒绝是好事还是配置过小？** 看下游容量、队列年龄、超时率与业务 SLO。拒绝保护资源，但参数需要容量实验确定。

**为什么不把每个步骤都 supplyAsync？** 多一层异步就多一处调度、上下文和取消边界，只有可并行的独立工作才有收益。

**如何验证取消？** 用 latch 确认任务已开始，再发出取消，检查任务退出与资源归还；不要只断言 future 的状态变成 cancelled。

## 可运行证据

`LanguageConcurrencyTest` 固定占满单线程与单槽队列，断言第三个任务被拒绝；另一个实验验证 CompletableFuture 等待超时/取消后供应者仍需显式释放。没有外部 HTTP 被取消的虚构结论。

## 来源与版本边界

- [官方资料 1](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html)
- [官方资料 2](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/CompletableFuture.html)
- [官方资料 3](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/Future.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
