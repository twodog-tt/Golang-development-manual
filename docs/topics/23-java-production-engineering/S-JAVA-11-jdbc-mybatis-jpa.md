---
id: S-JAVA-11
title: Java 数据接入：JDBC、MyBatis、JPA 与连接池
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "jdbc", "mybatis", "jpa", "hikari"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.spring.io/spring-framework/reference/data-access/jdbc/core.html
  - https://mybatis.org/mybatis-3/sqlmap-xml.html
  - https://docs.spring.io/spring-data/jpa/reference/jpa/transactions.html
  - https://github.com/brettwooldridge/HikariCP#configuration-knobs-baby
---

# Java 数据接入：JDBC、MyBatis、JPA 与连接池

## 30 秒版

> JDBC、MyBatis、JPA 改变映射与开发方式，不改变数据库隔离和锁的成本。先把 SQL、事务范围、查询数量与连接预算弄清楚，再决定抽象层。

## 用同一订单更新比较

| 方案 | 直接控制 | 需要额外关注 |
|---|---|---|
| JdbcTemplate | SQL、参数、行映射、影响行数 | 映射代码与批量策略 |
| MyBatis | 显式 SQL、动态条件与 resultMap | SQL分支、缓存、一对多映射 |
| JPA | 实体生命周期、关系与工作单元 | flush、脏检查、懒加载、N+1 |

本例选 JdbcTemplate，让条件更新与事务内顺序一眼可见。没有引入 MyBatis/JPA 依赖，因此下面对它们的说明不是运行验收。
换成 ORM 后，必须仍然检查最终 SQL 与影响行数，而不是只检查 `save` 返回对象。

## 影响行数是领域判断

```sql
UPDATE lab_accounts
SET available=available-:amount, reserved=reserved+:amount
WHERE merchant=:merchant AND available>=:amount;
```

返回 1 才说明成功预占。返回 0 是条件未满足，必须令订单与事件整体回滚。
“先 SELECT 可用余额，再无条件 UPDATE”在多个请求间存在竞争窗口；用更高层的 Repository 名字并不能关闭这个窗口。

所有值通过参数绑定。MyBatis 的 `#{}` 与 `${}` 不可混用：后者是文本替换，动态表名/排序列必须先经过固定允许列表，不能直接拼接用户输入。

## JPA 的几个时机差异

实体属性变化不等于 SQL 已经发送；flush 不等于事务已经提交。
懒加载在视图层触发会隐藏额外查询，或在会话关闭后失败。接口返回 DTO，在明确的读取范围内加载需要的字段，避免序列化触发不可见 I/O。

乐观锁版本字段能发现更新冲突，但调用者仍需定义冲突后是否重读、重试和保留哪个业务键。
多表业务操作应该由服务边界包住，而不是让多个 Repository 各自提交后再补救。

## 连接池是一条有限队列

本例 Hikari 最大 8、最小空闲 1、获取连接超时 1 秒；这些是可复现实验参数。
数据库 statement_timeout=3 秒、lock_timeout=1.5 秒；驱动另有 connect/socket timeout。
这些时钟保护不同阶段，不能把它们加在一起就宣称全链路截止时间。

生产观测至少包括连接活跃数、等待数、获取耗时、SQL耗时与事务持续时间。
当池满时，先查长事务、锁等待、泄漏和下游容量。池扩大前应测数据库能否承受新增并发。

SQL 初始化脚本只用于本地隔离数据库；生产应使用可审查的版本化迁移，并验证旧/新应用与迁移后的 schema 兼容。不要把 `spring.sql.init.mode=always` 当作迁移策略。

## 深挖问答

**readOnly 事务是否一定走只读副本？** 不一定，路由是额外配置与一致性契约。支付写入后的立即查询不能随意读到滞后副本。

**N+1 为什么可能压满池？** 更多往返延长连接持有时间，也增加数据库负载；要从真实 SQL 数量和执行计划判断。

**同一个线程里的多个 JdbcTemplate 调用一定共享事务吗？** 只有参与正确事务管理器与同一资源的数据访问才有这个保证，手动另开连接可能脱离事务。

## 证据与关联

`PaymentIT` 验证本例 JDBC 条件更新、行锁、唯一约束与回滚。MyBatis/JPA 仅提供选型和失效模式说明。
数据库机制继续读[PostgreSQL](../middleware/postgresql/index.md)，事务边界见[上一专题](S-JAVA-09-spring-transactions.md)。

## 来源与版本边界

- [官方资料 1](https://docs.spring.io/spring-framework/reference/data-access/jdbc/core.html)
- [官方资料 2](https://mybatis.org/mybatis-3/sqlmap-xml.html)
- [官方资料 3](https://docs.spring.io/spring-data/jpa/reference/jpa/transactions.html)
- [官方资料 4](https://github.com/brettwooldridge/HikariCP#configuration-knobs-baby)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
