---
id: S-JAVA-04
title: JVM 诊断实战：线程、NMT 与 JFR
module: java-production-engineering
level: senior
frequency: 5
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "jfr", "diagnostics", "jvm"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.oracle.com/en/java/javase/25/troubleshoot/diagnostic-tools.html
  - https://docs.oracle.com/en/java/javase/25/docs/specs/man/jcmd.html
  - https://docs.oracle.com/en/java/javase/25/core/virtual-threads.html
---

# JVM 诊断实战：线程、NMT 与 JFR

## 30 秒版

> 先用时间线判断慢在执行、排队还是等待，再选择线程 dump、NMT、JFR。诊断文件存在只证明采集成功；根因判断还需要代表性负载、事件和业务指标互相印证。

## 一次支付超时怎么查

| 问题 | 证据 | 下一步 |
|---|---|---|
| 请求是否进入服务 | 请求 ID、入口耗时与拒绝数 | 区分网关/应用入口 |
| 是否等待数据库连接 | Hikari active/pending、获取连接耗时 | 对照事务长度与池上限 |
| 是否等待数据库锁 | PostgreSQL 等待事件与 SQL | 定位持锁事务与资源顺序 |
| 是否真在烧 CPU | 进程 CPU、JFR 执行采样 | 看热点和调用分布 |
| 是否内存压力 | GC、RSS、NMT、分配采样 | 区分堆与 native |

本例入口并发 16，数据库连接池 8。出现等待时，这两个数是排查线索，不是调参答案。
直接把池扩成 80，可能把排队搬到数据库，令锁冲突与尾延迟更严重。

## 从轻量快照到有时间窗口的记录

```bash
jcmd "$PID" VM.version
jcmd "$PID" Thread.print -l
jcmd "$PID" VM.native_memory summary
jcmd "$PID" JFR.start name=payment settings=profile
# 复现一次有代表性的请求窗口
jcmd "$PID" JFR.stop name=payment filename=/受控目录/payment.jfr
jfr summary /受控目录/payment.jfr
```

PID、JDK 工具版本、启动参数和采集时间应随文件记录。NMT 需要进程启动时启用。
`Thread.print` 适合平台线程和锁快照；检查虚拟线程还应使用目标 JDK 支持的 `Thread.dump_to_file`，不要从传统 dump 中线程数少就断言没有请求积压。

JFR 的 profile 配置、持续时间和事件阈值会影响开销与可见性。正式环境先评估开销与数据访问范围；文件中可能包含栈、路径和业务上下文。

## 从事件到假设

假设一：大量业务时间消耗在 JDBC 等待。应看到入口时间增长、池等待或数据库等待上升，而 CPU 执行采样未出现对应热点。
若只看到 GC 事件，就把超时归因 GC，可能把同一时间发生的旁证误当主因。

假设二：虚拟线程阻塞了载体。先核对 JDK 版本、事件种类与调用路径，再看 native/foreign 调用等限制；JDK 25 不能套用 JDK 21 的全部 pinning 结论。

每个假设都要写出反证条件。例如：连接池等待为零且绝大部分耗时在外部 HTTP，扩大连接池就没有针对性。

## 实战自动采集范围

`verify.py` 启动带 NMT 的真实 Spring Boot JVM，执行支付与故障恢复后，调用 jcmd 采集线程、NMT 和 JFR。
报告记录诊断输出字节数与 JFR 文件大小，并要求非空。原始文件放在临时目录，运行结束清理。

这验证“工具可用、能连接到本次 JVM、采集有内容”，不验证某个生产事故根因，也不声称 profile 是 CPU 压测。
需要保留原始事故材料时，应另选受控输出目录与保留周期，不能只留下通过状态。

## 深挖问答

**单次线程 dump 能证明死锁吗？** JVM 报告的 monitor 死锁有明确含义；普通 WAITING 只说明该瞬间在等，需要多次快照或时间事件判断进展。

**为什么启动后才开的 NMT 不行？** NMT 启用方式取决于启动参数；缺失的历史 native 分配不能靠事后命令补齐。

**JFR 有文件就等于测试完成吗？** 这里只是采集门禁。容量、泄漏与根因需要单独的实验设计，见[内存预算](S-JAVA-03-jvm-memory-gc-containers.md)和[可观测与停机](S-JAVA-13-observability-graceful-shutdown.md)。

## 来源与版本边界

- [官方资料 1](https://docs.oracle.com/en/java/javase/25/troubleshoot/diagnostic-tools.html)
- [官方资料 2](https://docs.oracle.com/en/java/javase/25/docs/specs/man/jcmd.html)
- [官方资料 3](https://docs.oracle.com/en/java/javase/25/core/virtual-threads.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
