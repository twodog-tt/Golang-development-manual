---
id: S-JAVA-03
title: JVM 内存、GC 与容器预算
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "jvm", "gc", "containers"]
status: published
sources:
  - https://docs.oracle.com/en/java/javase/25/gctuning/available-collectors.html
  - https://docs.oracle.com/en/java/javase/25/troubleshoot/diagnostic-tools.html
  - https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html
---

# JVM 内存、GC 与容器预算

## 30 秒版

> `-Xmx` 只约束 Java 堆。容器还要容纳元空间、代码缓存、线程栈、直接内存及 native 库；先识别内存增长与暂停的来源，再选择收集器和参数。

## 用进程预算看内存

```text
容器内存上限
  > Java heap + metaspace + code cache + platform stacks
    + direct/native allocations + JVM/运行库开销 + 安全余量
```

上述分项不能简单用所有“reserved”相加：保留虚拟地址、已提交页和 RSS 含义不同。NMT、操作系统 RSS 与容器统计需要按时间对齐，并确认共享页、页缓存等统计口径。

| 症状 | 核查 | 常见误判 |
|---|---|---|
| Java heap OOM | GC 后存活集、支配树、分配速率 | 只加堆，不找无界缓存 |
| RSS 上升而堆稳定 | NMT、直接缓冲、线程数、native 库 | 把堆 dump 当成全部进程内存 |
| 容器 OOMKill，无 Java 异常 | 容器事件与内存峰值 | 认为 JVM 会先来得及抛 OOM |
| GC 暂停长 | GC 日志、CPU throttling、存活集 | 只比较平均暂停 |
| 频繁分配与回收 | JFR 分配样本、批次大小 | 把高分配率直接叫“泄漏” |

## 收集器选型靠工作负载

G1 是常见服务起点；ZGC 适合有更严格暂停诉求、且能承担并发收集资源成本的场景；Parallel GC 可以是吞吐优先批任务的比较项。
暂停目标不是硬实时保证。减少暂停不等于业务 p99 必定下降，数据库排队仍可能占主导。

在相同堆、CPU 限额、负载和数据集下记录吞吐、尾延迟、GC CPU、峰值 RSS 与失败率；只改变一个关键变量。
JDK 21 与 25 的 ZGC 实现和可用参数有演进，升级时从目标 JDK 文档与启动警告核对，避免照搬已删除的开关。

## 容器中的 CPU 与线程

容器 CPU quota 影响可用执行资源与 JVM 自适应选择。限制为 1 核并不会阻止程序创建大量线程，只会使可运行线程争抢时间。
需要把 GC、JIT、业务执行、网络与诊断成本一起计入 CPU 预算。

平台线程栈主要消耗 native 空间，虚拟线程的栈以不同方式管理；两者都不是“零成本”。每个请求还可能占用 DTO、缓冲、连接和 ThreadLocal。
因此内存治理要同时限制请求并发、队列长度、批量和单条消息大小。

## 可执行的取证步骤

```bash
# 必须在启动时启用，不能事后补回之前的 native 分配证据
java -XX:NativeMemoryTracking=summary -Xmx256m -jar target/java-payment-1.0.0.jar
jcmd "$PID" VM.native_memory baseline
# 经过有代表性的业务窗口后比较
jcmd "$PID" VM.native_memory summary.diff
```

先确认 PID 与目标实例；需要相同用户/命名空间及完整 JDK 工具。heap dump 可能占用大量磁盘、造成停顿，并包含业务数据，应按实际故障和访问权限使用。

## 深挖问答

**为什么不能把堆设成容器上限？** native、栈与 JVM 自身也需要内存，突发峰值会使容器提前杀进程。

**Full GC 后内存没降就是泄漏吗？** 可能是正常存活集、RSS 尚未归还、直接内存或统计口径。先对比堆使用与引用路径，再作结论。

**本仓库是否验证了 GC 调优收益？** 没有。本篇是原理与排障路线；实战只实际采集 NMT/JFR，并没有做不同收集器在容器压力下的性能对照。下一篇说明如何[采集与判读诊断证据](S-JAVA-04-jvm-diagnostics-jfr.md)。

## 来源与版本边界

- [官方资料 1](https://docs.oracle.com/en/java/javase/25/gctuning/available-collectors.html)
- [官方资料 2](https://docs.oracle.com/en/java/javase/25/troubleshoot/diagnostic-tools.html)
- [官方资料 3](https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
