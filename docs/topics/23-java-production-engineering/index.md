# 23 Java 语言与生产工程

16 篇 | 后端与系统工程主线 | [返回专题索引](../../topic-catalog.md)

面向已有后端经验、希望独立开发与维护 Java 服务的工程师。以 **Java 25 LTS** 为主线，保留 **Java 21** 兼容验证；从语言与 JVM 出发，完成一个带真实 PostgreSQL、幂等订单、资金预占和 Outbox 恢复的 Spring Boot 项目。
无需先学 Go；数据库、消息和系统设计原理复用现有模块，本文只补 Java 机制与工程边界。

## 专题目录

| ID | 专题 | 学习重点 |
|---|---|---|
| [S-JAVA-01](S-JAVA-01-type-system-collections-money.md) | Java 类型、集合与金额建模 | 类型、相等性、集合与精确金额 |
| [S-JAVA-02](S-JAVA-02-jvm-classloading-jit.md) | JVM 类加载、字节码与 JIT 热身 | 类加载身份、初始化、字节码与热身 |
| [S-JAVA-03](S-JAVA-03-jvm-memory-gc-containers.md) | JVM 内存、GC 与容器预算 | 堆/native预算、收集器与容器 |
| [S-JAVA-04](S-JAVA-04-jvm-diagnostics-jfr.md) | JVM 诊断实战：线程、NMT 与 JFR | 真实线程/NMT/JFR采集与判读边界 |
| [S-JAVA-05](S-JAVA-05-memory-model-locks.md) | Java 内存模型、锁与并发不变量 | 可见性、原子性、锁与安全发布 |
| [S-JAVA-06](S-JAVA-06-executors-completablefuture.md) | 线程池、CompletableFuture 与截止时间 | 有界队列、组合结果与超时取消 |
| [S-JAVA-07](S-JAVA-07-virtual-threads-cancellation.md) | 虚拟线程、资源限流与协作取消 | JDK版本差异、许可预算与中断释放 |
| [S-JAVA-08](S-JAVA-08-spring-di-aop.md) | Spring 依赖注入、自动配置与 AOP 边界 | 构造注入、自动配置与代理调用路径 |
| [S-JAVA-09](S-JAVA-09-spring-transactions.md) | Spring 事务：代理、回滚与资金一致性 | 代理自调用、异常回滚与真实SQL故障 |
| [S-JAVA-10](S-JAVA-10-spring-web-validation-security.md) | Spring Web：校验、错误契约与商户隔离 | 严格输入、错误契约与商户授权 |
| [S-JAVA-11](S-JAVA-11-jdbc-mybatis-jpa.md) | Java 数据接入：JDBC、MyBatis、JPA 与连接池 | SQL影响行数、ORM时机与连接池 |
| [S-JAVA-12](S-JAVA-12-kafka-outbox-inbox.md) | Java 消息接入：Kafka、Outbox 与 Inbox | 发布租约、消费者去重与Kafka接入边界 |
| [S-JAVA-13](S-JAVA-13-observability-graceful-shutdown.md) | Java 可观测、健康检查与优雅停机 | 健康信号、指标设计与停止协议 |
| [S-JAVA-14](S-JAVA-14-go-java-contracts-migration.md) | Go 与 Java 协作：接口契约与渐进迁移 | 字符串金额、未知结果与单写迁移 |
| [S-JAVA-15](S-JAVA-15-payment-reservation-lab.md) | Java 支付实战：订单、资金预占与故障恢复 | 完整订单/预占/终态与故障恢复 |
| [S-JAVA-16](S-JAVA-16-build-test-delivery.md) | Java 工程交付：构建、测试与兼容门禁 | wrapper、JUnit/集成分层、双JDK证据 |

## 按目标选择路线

- **首次建立 Java 生产能力**：01 → 16（跑通环境）→ 02 / 03 / 04 → 05 / 06 / 07 → 08 / 09 / 10 → 11 / 12 / 13 → 15。
- **已有 Java 项目经验**：先跑 15，带着代理、锁、取消、去重和诊断问题回读 04 / 07 / 09 / 12，再读 16 审视交付门禁。
- **Go 工程师进入 Java**：01 → 05 / 07 → 08 / 09 → 14 → 15；对照两种语言的取消和接口语义，不把 JVM 线程模型直接等同于 goroutine。

| 练习阶段 | 产出 | 完成标准 |
|---|---|---|
| 语言与JVM | 金额值对象、集合等价性、诊断记录 | 能区分表示错误、堆/native增长和等待型延迟 |
| 并发与框架 | 资源预算、事务边界图 | 能解释超时不等于停止、自调用不经过代理 |
| 支付与消息 | 订单状态机、数据库约束与事件 | 并发不超支、失败不留半笔事实、重投不重复本地效果 |
| 交付与协作 | 两个JDK的报告与Go客户端 | 无跳过测试、可查证版本/源码摘要及未覆盖范围 |

## 一键实战

```bash
cd examples/java-payment
export JAVA_HOME=/你的/JDK25/目录
docker pull postgres:17-alpine
python3 verify.py --report /tmp/java-payment/java25.json
```

需要完整 JDK 25（兼容实验可用21）、Docker、Go 1.24.2+、Python 3.10+；首次运行需网络下载 Maven 与依赖。
[项目 README](https://github.com/twodog-tt/Golang-development-manual/tree/master/examples/java-payment)解释隔离、启动、12项JUnit与端到端故障矩阵。
本地 token、LABUSD 与通知表仅用于实验；不是渠道支付、完整复式账本、Kafka集群或生产容量验收。

## 与已有内容衔接

- [Go 生产工程](../16-go-production-engineering/index.md)：跨语言比较错误、测试与交付契约。
- [PostgreSQL](../middleware/postgresql/index.md)：锁、隔离、WAL 与恢复；[Kafka](../middleware/kafka/index.md)：分区、消费与消息语义。
- [系统设计](../03-system-design/index.md)：幂等、状态机与一致性，不再维护第二套通用定义。
- [支付与稳定币](../18-web3-payments-stablecoin/index.md)：完整账本、渠道状态机、对账与清结算。
- [云原生](../09-cloud-native/index.md)：容器、探针、可观测与交付；本文不重复基础设施教程。

## 证据范围

01 / 05 / 06 / 07 对应无外部服务的确定性测试；04 与 08～16 对应项目中的特定集成或故障路径，具体覆盖看各篇正文。
02 / 03 为机制解释。MyBatis/JPA、Kafka、生产身份体系、容器GC性能、指标后端与滚动迁移未实现为本项目运行组件。
