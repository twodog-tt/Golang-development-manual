---
id: S-JAVA-16
title: Java 工程交付：构建、测试与兼容门禁
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "maven", "junit", "delivery", "compatibility"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.spring.io/spring-boot/system-requirements.html
  - https://maven.apache.org/wrapper/
  - https://maven.apache.org/surefire/maven-failsafe-plugin/
  - https://www.oracle.com/java/technologies/java-se-support-roadmap.html
---

# Java 工程交付：构建、测试与兼容门禁

## 30 秒版

> 固定构建入口、记录实际依赖和运行版本，让单测、真实数据库集成、故障恢复与双 JDK 验证各自证明对应行为。构建成功不能自动替代运行兼容或生产验收。

## 本项目版本契约

| 项 | 约定 | 理由 |
|---|---|---|
| 主运行线 | JDK 25 LTS | 采用当前 LTS 能力与诊断方式 |
| 兼容运行线 | JDK 21 LTS | 验证现有服务常见运行环境 |
| 编译 API/字节码 | release 21 | 同一源码不依赖 25 独有 API |
| 框架 | Spring Boot 4.2.0 | 明确当前示例依赖，不隐式追最新版 |
| 构建 | Maven Wrapper 3.9.11 | 固定下载地址与 SHA-256 |
| 数据库实验 | PostgreSQL 17-alpine | 与隔离 harness 一致；报告记录镜像 ID |

版本依据在 2026-11-23 复核。25/21 的 LTS 身份不代表所有发行商支持期限相同；正式采购/运行应核对所选供应商。
`postgres:17-alpine` 是会更新的标签，报告里的 image ID 才标识本次本地对象；跨机器完全复现还需固定架构对应 digest。

## 分层测试怎样执行

```bash
# 无外部服务的语言/并发单测
./mvnw -B -ntp test
# 完整验证：创建隔离数据库，运行 clean verify -Pintegration 和真实进程故障
python3 verify.py --report /tmp/java-payment/result.json
```

Surefire 运行 `*Test`；Failsafe 在 integration profile 的 integration-test/verify 阶段运行 `*IT`。
直接 `mvn test` 不含 PostgreSQL 集成测试。运行器要求两组指定套件都存在、错误/失败/跳过均为零，清理成功后才写通过报告。

生产代码由 Maven parent 管理依赖版本；审查升级时比较有效 POM 与依赖树，而不是给每个传递依赖随意指定版本。
wrapper 的校验和保护 Maven 分发包完整性，不自动证明所有依赖可信；供应链审查仍是额外门禁。

## Java 25 与 21 的兼容判断

分别设置 JAVA_HOME 后运行完整 harness，使用各自 JDK 编译和启动。
只在 25 上 `--release 21` 编译，不能证明在 21 上反射、驱动、启动和诊断都可用。
同时通过也只覆盖报告列出的功能路径，不涵盖任意 OS、架构、生产负载与全部依赖功能。

本地记录见项目 `local-verification-java25.json` 与 `local-verification-java21.json`，附带源码摘要，避免旧报告被误认为当前代码结果。
CI 对两个 JDK 分别跑同一命令；报告作为工件保留，GitHub Actions 真正运行的状态与本地测试状态分别说明。

## 发布与回退要验证什么

数据库变更先做向后兼容扩展，再切换应用，再在确认无旧调用者后收缩；新应用写出的状态应能被回退版本识别。
订单幂等记录和 Outbox 不能因发布而清空。启动失败时保持旧事实，不能把删库作为重试方式。

本地 schema 初始化不是迁移工具；本项目没有容器应用镜像、Kubernetes 部署或生产回退演练。
需要学习交付基础设施可复用[云原生模块](../09-cloud-native/index.md)，不在语言路线重复维护一套。

## 深挖问答

**12 个测试就足以证明支付安全了吗？** 数量不是保证。这里重点是可观察的并发、回滚和恢复路径，仍有清楚列出的未覆盖边界。

**为什么报告必须等清理结束才写 passed？** 进程/容器泄漏也是本地实验失败，不能把测试断言通过与整个运行器完成混为一谈。

**依赖升级后应该重跑哪些？** 至少双 JDK 构建、真实 JDBC 事务、HTTP 契约、Outbox 故障与诊断；若只改文章错字，无需重跑全部支付实验。

回到[16 篇目录](index.md)按路线学习，或直接从[完整支付实战](S-JAVA-15-payment-reservation-lab.md)查验本篇门禁。

## 来源与版本边界

- [官方资料 1](https://docs.spring.io/spring-boot/system-requirements.html)
- [官方资料 2](https://maven.apache.org/wrapper/)
- [官方资料 3](https://maven.apache.org/surefire/maven-failsafe-plugin/)
- [官方资料 4](https://www.oracle.com/java/technologies/java-se-support-roadmap.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
