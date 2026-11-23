---
id: S-JAVA-10
title: Spring Web：校验、错误契约与商户隔离
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "spring-web", "validation", "authorization"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-validation.html
  - https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-ann-rest-exceptions.html
  - https://docs.spring.io/spring-security/reference/servlet/authorization/method-security.html
---

# Spring Web：校验、错误契约与商户隔离

## 30 秒版

> 校验回答“输入是否符合契约”，认证回答“是谁”，授权回答“能操作哪条事实”。三者必须独立成立；接口不能相信调用者自己传来的 merchantId。

## 入口到领域对象的顺序

```text
HTTP解析与大小限制 → DTO结构/字段校验 → 身份认证
 → 资源授权/商户范围 → 领域值对象 → 有界准入 → 事务服务
```

框架实际解析和校验可能早于控制器中的认证。本地例子使用控制器 token 校验，便于看清路径；正式服务应在成熟安全链与网关上实现认证、请求大小限制、TLS 和速率控制，避免未认证请求先消耗大量解析资源。

| 请求 | 本例结果 | 语义 |
|---|---|---|
| 缺失或错误 token | 401 | 身份未建立 |
| 数字 amount、非规范字符串、未知字段 | 422 | 输入契约不成立 |
| 他商户订单 ID | 404 | 在当前商户范围内不存在 |
| 同键不同金额 / 相反终态 | 409 | 与已有事实冲突 |
| 准入许可用尽 | 429 | 当前预算不足 |

真实服务需要固定这些映射并向客户端说明，不能依赖框架升级前后的默认错误页面。
本例使用 ProblemDetail 输出状态与稳定错误码文本，不返回 SQL、堆栈或完整 token。

## DTO 与领域约束各负其责

Bean Validation 约束 key 的长度与字符集；AtomicAmount 约束类型、规范表达和范围。
数据库 CHECK 再保护绕过 Java 入口的写入。不要因有 `@Valid` 就把所有业务约束从 Service 中移除。

JSON 字符串与数字不能随意互转，尤其跨 Go、Java、JavaScript 时。为了测试这一点，harness 实际发送数字 token，不能只构造一个已经被 Java 类型系统约束好的 DTO。

## 商户范围进入每个查询和变更

本例把三段随机 token 分别映射到 alpha、beta 和内部发布权限；商户身份不从请求体获取。
`SELECT ... WHERE merchant=? AND id=?` 与状态更新均保留范围条件。

只在 GET 检查权限、在 capture/release 漏掉权限，会形成直接对象引用漏洞。
只有 UUID 难猜并不能授权；即使调用者已知道对方订单 ID，系统也必须拒绝操作。

常量时间比较只是本地 token 验证的一个细节，不构成完整身份体系。本例没有 Spring Security、OAuth2、JWT 轮换、CSRF 会话方案或审计平台，不能将它直接公开到互联网。

## 准入放在事务之前

本例最多允许 16 个同时进入的操作，连接池最多 8；业务调用后在 finally 归还许可。
若在持有数据库连接后才等待限流许可，会在等待期间占住稀缺资源。拒绝时也要让调用者保留原幂等键，避免重试变成新订单。

## 深挖问答

**全局异常处理为什么不 catch Throwable？** 应保留进程级错误与框架处理路径；业务错误显式映射，未知内部错误返回稳定的服务端故障并在受控日志中关联请求。

**管理员发布 token 能否冒充商户？** 本例分别比较权限，没有把内部发布权限自动提升为任意商户写权限。

**校验通过就能扣款吗？** 余额与订单状态是随并发变化的事实，必须进入事务重新判定。

## 可运行证据

harness 实际验证错误 token、内部发布权限、跨商户读取/确认拒绝、未知字段和非规范金额。准入过载、生产安全链与网关大小限制是设计讨论，未声称完成验收。下一步读[事务](S-JAVA-09-spring-transactions.md)。

## 来源与版本边界

- [官方资料 1](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-controller/ann-validation.html)
- [官方资料 2](https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-ann-rest-exceptions.html)
- [官方资料 3](https://docs.spring.io/spring-security/reference/servlet/authorization/method-security.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
