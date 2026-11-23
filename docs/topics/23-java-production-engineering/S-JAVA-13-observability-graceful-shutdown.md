---
id: S-JAVA-13
title: Java 可观测、健康检查与优雅停机
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "observability", "actuator", "shutdown"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.spring.io/spring-boot/reference/actuator/endpoints.html
  - https://docs.spring.io/spring-boot/reference/web/graceful-shutdown.html
  - https://docs.spring.io/spring-boot/reference/actuator/metrics.html
---

# Java 可观测、健康检查与优雅停机

## 30 秒版

> 健康检查回答能否接流量，指标回答系统如何运行，业务对账回答事实是否正确。停机则要停止新任务、处理在途工作、释放资源并保留可恢复的持久化状态。

## 四类信号与故障位置

| 信号 | 支付服务示例 | 注意 |
|---|---|---|
| 请求 | 延迟、错误、拒绝、在途数 | 分开排队与执行时间 |
| 资源 | JVM/GC、连接池、CPU/内存 | 与实例、JDK、发布版本关联 |
| 业务 | 预占、确认、释放、守恒差额 | 不能只看 HTTP 200 |
| 恢复 | 最老 Outbox 年龄、blocked、重试、租约 | 积压数量小也可能卡住关键事件 |

订单 ID、商户 ID、eventId 适合受控日志/trace 关联，不适合作为无限增长的时序标签。
日志不要携带完整 token、密码或敏感请求体；异常栈与业务错误码分层记录。

## Actuator 暴露范围

本例只通过 HTTP 暴露 health，不暴露 env、heapdump、loggers 等管理端点；health 不展示组件细节。
这只是本地实验的最小面。正式环境还要把管理端口的网络可达性与授权一起配置，不能认为路径带 actuator 就自然安全。

当前实验使用一个健康状态等待应用/数据库可用，没有实现编排器专用的 liveness/readiness 路由，也未启动 Prometheus 或 OTel Collector。
正式服务应避免把可恢复的数据库短故障直接等同于进程必须重启；readiness、liveness 和业务降级是不同决定。

## 停机的顺序

```text
撤出流量 / 关闭准入
 → 停止调度和领取新事件
 → 在预算内完成在途工作
 → 提交或回滚，保留未知状态和租约
 → 关闭执行器、HTTP与数据库资源
 → 退出进程
```

Spring Boot 提供 web server 的优雅停机阶段，具体拒绝新请求方式受服务器实现影响。
后台任务需要自己的生命周期协调；不能以为 HTTP 停机自动覆盖所有自建线程。

本例明确 `server.shutdown=graceful`，每个关闭阶段预算 5 秒。运行器 SIGTERM 后最多等待 12 秒，超时会强制清理并把实验标成失败。
每阶段预算不等于整个进程恰好 5 秒退出，外层编排器终止期限还需覆盖总收尾时间。

## 崩溃恢复比钩子更可靠

SIGKILL、OOMKill、节点失联可能完全不执行关闭钩子；正确性不能依赖 finally 或 shutdown hook 必定执行。
本例用 Runtime.halt 验证发布器真死后仍能依据数据库 Outbox 和消费者 Inbox 恢复。
lease 的意义就在于持有者不必正常交接，重启者仍能从持久化事实继续。

## 深挖问答

**health=UP 能证明订单正确吗？** 不能。需要业务状态与资金守恒核对；空跑健康接口也不能验证主要链路的容量。

**服务停止接新 HTTP，就等于滚动升级无损吗？** 还需要流量摘除传播、长连接、在途事务、后台消息、Pod 宽限期和版本兼容的联合验证。

**为什么这篇有 harness 标签但没有完整指标平台？** 标签只对应实战中的 health 等待、jcmd/JFR 采集与 SIGTERM 退出检查；表内指标和编排器流程是设计路线，尚未验收。

从[JVM 诊断](S-JAVA-04-jvm-diagnostics-jfr.md)拿到运行信号，再在[交付验证](S-JAVA-16-build-test-delivery.md)中明确可声称的范围。

## 来源与版本边界

- [官方资料 1](https://docs.spring.io/spring-boot/reference/actuator/endpoints.html)
- [官方资料 2](https://docs.spring.io/spring-boot/reference/web/graceful-shutdown.html)
- [官方资料 3](https://docs.spring.io/spring-boot/reference/actuator/metrics.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
