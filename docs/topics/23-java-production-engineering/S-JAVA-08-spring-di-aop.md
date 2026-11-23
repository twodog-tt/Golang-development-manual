---
id: S-JAVA-08
title: Spring 依赖注入、自动配置与 AOP 边界
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "spring", "di", "aop"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.spring.io/spring-framework/reference/core/aop/proxying.html
  - https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html
  - https://docs.spring.io/spring-boot/reference/using/auto-configuration.html
---

# Spring 依赖注入、自动配置与 AOP 边界

## 30 秒版

> Spring 容器负责组装对象与生命周期，AOP 代理在调用边界加入事务等行为。先画清对象依赖和真实调用路径，再判断某个注解是否生效。

## 实战对象图

```mermaid
flowchart LR
    API[PaymentApi] --> PROXY[PaymentService 事务代理]
    PROXY --> S[PaymentService 目标对象]
    S --> J[JdbcTemplate]
    J --> D[受限 Hikari DataSource]
    API --> O[OutboxPublisher]
    O --> T[TransactionTemplate]
    T --> D
```

构造函数显式声明必要依赖，让对象在创建后就具备可用状态。循环依赖常说明职责或生命周期混在一起；先重划边界，避免用延迟注入把问题隐藏到第一次请求。

## 自动配置并不等于没有配置

Spring Boot 根据 classpath、属性与已存在的 Bean 决定配置内容。自己声明 DataSource 后，数据库连接的关键行为由这个 Bean 决定，不应再假设某条 `spring.datasource.hikari.*` 必然作用于它。

本例在 `DatabaseConfiguration` 手动校验回环地址和 `java_lab_*` 库名，并设置最大池 8、获取连接 1 秒及 PostgreSQL 超时。它是本地实验隔离措施，不是生产连接池调优模板。

配置排查先查最终 Bean、属性绑定与条件报告，再查 profile 和环境变量覆盖顺序。日志中只输出脱敏配置，不能为了“看清楚”打印密码和完整请求 token。

## 代理路径决定增强路径

接口代理与子类代理有不同限制；final 类/方法、可见性、调用是否经过代理都影响增强。
不要把某个 Spring Boot 默认代理选项当成所有 Spring 应用的规则。

```java
@Service
class OrderService {
    public void outer() { inner(); } // this.inner，没有回到代理
    @Transactional
    public void inner() { /* 数据写入 */ }
}
```

上例是反例：使用通常的代理模式时，self-invocation 不触发该次事务增强。
修复可以是由另一个 Bean 调用公开事务方法，或用 TransactionTemplate 明确执行块；选择最简单、能被集成测试观察的边界。

本项目 API 通过注入的 PaymentService 调用 reserve/capture/release，事务开在外部代理边界；finish 是私有辅助方法，在已存在事务中执行。

## 生命周期与并发

默认单例 Bean 可以被多个请求同时使用；“只有一个对象”不代表方法串行执行。
请求 DTO 不应存为 Bean 字段。无状态服务、不可变依赖与数据库事务比“给整个 Service 加 synchronized”更能适应多实例部署。

初始化钩子应做必要校验，不做无限期外部等待。关闭时要停止生产新任务、结束在途工作，再释放连接；不能只依赖 daemon 线程自然消失。

## 深挖问答

**new 一个 Service 再调用可以测试事务吗？** 只能测试普通 Java 方法逻辑。验证代理、事务和实际提交需要容器与真实数据库。

**为什么自调用失败时没有报错？** 注解是元数据，未经过代理就没有相应拦截器执行；目标方法仍可正常运行并以自动提交写库。

**单测 mock 掉 JdbcTemplate 可以证明回滚吗？** 不能。它最多验证调用。本例的 `PaymentIT` 向真实 PostgreSQL 写入并比较事务外可见事实。

## 可运行证据

`PaymentIT` 的 TransactionProbe 比较外部代理调用与自调用，直接断言事务是否活跃及记录是否保留；细节见[Spring 事务](S-JAVA-09-spring-transactions.md)。没有把所有 AOP 或自动配置分支都标成已验收。

## 来源与版本边界

- [官方资料 1](https://docs.spring.io/spring-framework/reference/core/aop/proxying.html)
- [官方资料 2](https://docs.spring.io/spring-framework/reference/core/beans/dependencies/factory-collaborators.html)
- [官方资料 3](https://docs.spring.io/spring-boot/reference/using/auto-configuration.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
