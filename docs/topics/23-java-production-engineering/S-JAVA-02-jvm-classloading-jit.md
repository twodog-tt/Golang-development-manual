---
id: S-JAVA-02
title: JVM 类加载、字节码与 JIT 热身
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "jvm", "classloading", "jit"]
status: published
sources:
  - https://docs.oracle.com/javase/specs/jls/se25/html/jls-12.html
  - https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html
  - https://openjdk.org/projects/code-tools/jmh/
---

# JVM 类加载、字节码与 JIT 热身

## 30 秒版

> Java 源码先编译成字节码，HotSpot 执行时再解释或编译热点。类加载、初始化、JIT 和依赖版本分别解释不同故障；发布前必须把冷启动与稳定运行分开测量。

## 启动到稳定运行的链路

```mermaid
flowchart LR
    A[源码与依赖] --> B[javac release 21]
    B --> C[字节码与可执行 jar]
    C --> D[加载与链接]
    D --> E[类初始化]
    E --> F[解释执行与热点编译]
    F --> G[稳定负载下观测]
```

这不是所有类统一通过的一道流水线：类会按使用情况逐步加载，符号解析也可能延后。静态初始化中的网络调用可能把首次业务请求拖慢，即使进程健康接口已能响应。

| 现象 | 第一组证据 | 修复方向 |
|---|---|---|
| UnsupportedClassVersionError | 构建 JDK、`--release`、运行 JDK | 统一目标字节码与依赖最低版本 |
| NoSuchMethodError | 完整依赖树、实际加载的 jar | 解决编译/运行依赖冲突 |
| ClassNotFoundException | 类名、模块/类路径、打包内容 | 检查遗漏和动态加载路径 |
| 首次调用慢，随后变快 | 类加载、初始化、JIT、连接建立时间 | 分离热身与稳态指标 |
| 运行后退优化或抖动 | JFR 编译事件、代码缓存、CPU | 用真实调用分布复现 |

## 类的身份与初始化边界

类名相同也可能不是同一个运行时类型：定义它的 ClassLoader 也是类型身份的一部分。
插件隔离、应用容器、热部署时，出现“X 不能转换为 X”先核查加载器，而不是新增强制转换。

静态字段初始化按类初始化规则执行。不要在静态初始化中读取必须可动态切换的租户配置，也不要泄露尚未构造完的实例。初始化失败可能影响后续对此类的使用，重试业务请求未必能恢复。

生产服务用依赖注入显式表达生命周期；类加载器缓存、线程上下文加载器和 ThreadLocal 的长引用可能阻止卸载。它们与普通业务对象泄漏的取证路径不同。

## 编译兼容与运行兼容是两件事

实战在 JDK 25 上构建，但 `java.version=21` 让编译器使用 Java 21 的语言/API 目标。
这只能约束本项目编译；第三方依赖的字节码、反射访问和 native 库仍需在目标 JDK 实际启动验证。

```bash
./mvnw -B -ntp dependency:tree
jar tf target/java-payment-1.0.0.jar
javap -verbose target/classes/cn/wenyi/knowledge/payment/AtomicAmount.class
```

先确认依赖来源和 class major version，再分析启动日志。不能靠把 JDK 降级来随机消除依赖冲突。

## JIT 与基准测试的边界

微基准会受到死代码消除、常量折叠、分支分布和逃逸分析影响。比较集合操作应使用 JMH 的 fork、热身和结果消费机制；比较订单 API 则需要真实数据库、并发、请求分布和端到端分位延迟。

热身可以减少首批请求的额外开销，但不能掩盖启动 SLO。发布报告应同时记录启动到可接流量、首个请求、稳态 p95/p99，以及测试时的 CPU 限额。

## 深挖问答

**字节码能运行就说明升级成功了吗？** 还需要覆盖反射、序列化、TLS、数据库驱动、诊断工具和业务恢复路径。实战的双 JDK harness 只覆盖其列出的路径。

**每次变慢都先调 JIT 参数吗？** 先区分 CPU 执行、连接池排队、锁等待和外部 I/O；多数业务等待不是编译器导致的。

**为什么本篇没有性能数字？** 仓库没有提供 JMH 对照和生产负载采样，因此这里只解释机制，不把本地功能测试包装成吞吐结论。继续阅读[JVM 诊断](S-JAVA-04-jvm-diagnostics-jfr.md)。

## 来源与版本边界

- [官方资料 1](https://docs.oracle.com/javase/specs/jls/se25/html/jls-12.html)
- [官方资料 2](https://docs.oracle.com/en/java/javase/25/docs/specs/man/java.html)
- [官方资料 3](https://openjdk.org/projects/code-tools/jmh/)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
