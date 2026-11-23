---
id: S-JAVA-05
title: Java 内存模型、锁与并发不变量
module: java-production-engineering
level: senior
frequency: 5
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "jmm", "locks", "concurrency"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.oracle.com/javase/specs/jls/se25/html/jls-17.html
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/package-summary.html
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/atomic/package-summary.html
---

# Java 内存模型、锁与并发不变量

## 30 秒版

> happens-before 说明一个线程的动作怎样可靠地被另一个线程观察到；volatile 不能让复合操作自动原子化。先界定要保护的状态，再选锁、原子操作或不可变发布。

## 三类问题分开处理

| 问题 | 例子 | 方案 |
|---|---|---|
| 可见性与顺序 | 工作线程何时看到配置 | 安全发布、volatile、锁或并发工具 |
| 原子更新 | 多线程递增本地计数 | AtomicLong/CAS 或锁 |
| 组合不变量 | available 与 reserved 同步变化 | 同一临界区；跨实例则数据库事务 |

`volatile long count` 的 `count++` 仍是读、计算、写的组合。AtomicLong 能保护单变量更新，却不能让两个互相依赖的 AtomicLong 形成一笔资金转移。
实战不依赖 JVM 本地锁协调多个服务实例，而使用行锁、条件更新与数据库约束。

## 一个可证明的发布关系

```java
class Result { int value; }
Result result = new Result();
CountDownLatch ready = new CountDownLatch(1);
// 写线程：
result.value = 42;
ready.countDown();
// 读线程：
if (!ready.await(3, TimeUnit.SECONDS)) throw new TimeoutException();
assert result.value == 42;
```

countDown 前的写入通过 await 成功返回建立可见关系。用 `sleep(100)` 替换 await 并不能建立这种关系，只是让故障更难复现。
`Thread.start/join`、锁释放/后续获取、并发队列的发布与获取也有相应语义；应引用具体工具契约。

## 锁怎么选

`synchronized` 适合词法范围清晰的互斥；ReentrantLock 适合需要可中断获取、限时获取或多个 Condition 的情况。
公平锁可能降低某些饥饿风险，但有调度成本；不是保证业务公平的队列协议。

持有锁时尽量不执行外部 I/O。多个锁必须约定获取顺序；超时退出需要明确清理已占资源。`tryLock` 失败后不可继续执行依赖临界区的逻辑。

CAS 适合短小的状态更新与可安全重试的计算。更新函数里调用付款接口会因为重试重复产生副作用。
复杂状态机不要为了“无锁”而把可读、可验证的事务拆成多个无法一起提交的原子变量。

## 安全发布与不可变对象

final 字段有专门的初始化语义，但前提包括正确构造；构造函数把 `this` 注册给外部线程可能暴露半初始化对象。
不可变快照通过安全引用替换，常比大量细粒度锁更易维护。快照过期与更新顺序仍需版本或单写者约束。

ThreadLocal 是线程范围存储，不是请求上下文的自动传播协议。线程复用、异步切换及大量虚拟线程都要求重新评估它的生命周期与成本。

## 深挖问答

**ConcurrentHashMap 能用于订单幂等吗？** 可用于单实例缓存加速，不能替代重启后仍存在、跨实例一致的数据库唯一约束。

**单元测试没观察到旧值能证明没有数据竞争吗？** 不能；有数据竞争的结果不一定每次出现。测试应断言已建立的同步关系，而不是把“跑了很多次没出错”当内存模型证明。

**什么时候用 LongAdder？** 高频统计汇总可以考虑；读取不提供用于资金判定的线性一致快照，不能拿来执行余额检查。

## 可运行证据

`LanguageConcurrencyTest` 验证 latch 发布普通字段、原子递增不丢更新，以及中断后的资源释放；没有编写依赖竞态概率的“偶发失败测试”。继续阅读[任务执行与取消](S-JAVA-06-executors-completablefuture.md)。

## 来源与版本边界

- [官方资料 1](https://docs.oracle.com/javase/specs/jls/se25/html/jls-17.html)
- [官方资料 2](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/package-summary.html)
- [官方资料 3](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/concurrent/atomic/package-summary.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
