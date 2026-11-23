---
id: S-JAVA-14
title: Go 与 Java 协作：接口契约与渐进迁移
module: java-production-engineering
level: senior
frequency: 4
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "go", "interoperability", "migration"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://pkg.go.dev/net/http
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.net.http/java/net/http/HttpClient.html
  - https://www.rfc-editor.org/rfc/rfc9110.html
---

# Go 与 Java 协作：接口契约与渐进迁移

## 30 秒版

> 跨语言协作先对齐金额、身份、幂等、错误和超时语义，再讨论序列化框架。迁移期间保留单一写入所有者，禁止用双写把同一笔业务意图变成两笔资金操作。

## 本例契约

| 字段/行为 | Go | Java 服务 |
|---|---|---|
| amount | string | 原始 JSON token 必须为字符串 |
| idempotencyKey | 同一业务意图保持不变 | merchant + key 唯一 |
| 商户 | token 对应身份 | 从认证结果派生，不信任 body |
| 超时 | context 限制本地等待 | 提交可能已经完成 |
| 重试 | 查询同键后决定 | 相同参数返回原订单；变参冲突 |
| 状态 | 读取响应事实 | RESERVED → CAPTURED / RELEASED |

金额不能穿过 float64 中间层；UUID 不应被客户端解析成带数值含义的业务序号。时间若加入契约，要明确时区、精度及截止时间由谁判定。

## 可运行客户端

```bash
# token 放环境变量，值来自你自己启动的本地服务；不要把值写进参数或文档
export PAYMENT_TOKEN='本地商户token'
go run ./examples/java-payment/client -base-url http://127.0.0.1:8080 -key order-42 -amount 30
go run ./examples/java-payment/client -base-url http://127.0.0.1:8080 -key order-42 -query
```

客户端只允许 HTTP 回环地址，使用标准库与 3 秒 context，限制响应大小，并验证返回的业务键和字符串金额。
写请求超时会输出“结果未知，按原键查询”，不会自动生成新键，也不会把本地取消解释成远程回滚。
完整 harness 会用随机 token 实际运行 Go 创建与查询，核对同一 UUID 与余额。

## 为什么 HTTP 超时不能直接重建订单

```mermaid
sequenceDiagram
    participant G as Go调用方
    participant J as Java服务
    participant D as 数据库
    G->>J: POST key=K
    J->>D: COMMIT
    J--xG: 回包丢失
    G->>J: GET by-key K
    J-->>G: 原订单与当前状态
```

超时只说明调用方没得到确定响应。若改成 K2 重试，就会绕过 K 的唯一约束。
即使查询暂时没看到，也要考虑请求仍在执行或副本滞后，依赖同键重试与服务端幂等收敛，而不是贸然换键。

## 渐进迁移的实施顺序

1. 固定语言无关契约，保存合法/非法样例和错误映射。
2. Java 先承担读取或无副作用的影子计算，比较结果及查询口径。
3. 按商户或业务键路由写入，每个意图始终只有一个权威写入方。
4. 切流前检查旧未完成订单、消息、版本字段和幂等记录是否能继续处理。
5. 回退只切执行路由，不清空历史事实；新状态必须能被回退版本理解。

影子请求不能真实扣款、发送通知或创建可结算订单。若共享数据库，也不代表可以让两套服务独立演化同一 schema 而不做兼容验证。

## 深挖问答

**Go context 取消会中断 Java 事务吗？** 不保证。连接断开和服务端事务取消是不同机制；资金事实以持久化状态为准。

**能同时写 Go 库与 Java 库再比较吗？** 写入本身可能已经产生副作用。生产迁移应设计单写、CDC/事件投影和对账，而不是把双写当保险。

**本例验证迁移了吗？** 没有生产切流。已验证的是标准库 Go 客户端与真实 Java API 的创建/查询契约，以及代理丢回包后的同键恢复；迁移步骤是设计方法。

继续读[金额建模](S-JAVA-01-type-system-collections-money.md)、[支付实战](S-JAVA-15-payment-reservation-lab.md)与既有[微服务模块](../15-microservices-exchange/index.md)。

## 来源与版本边界

- [官方资料 1](https://pkg.go.dev/net/http)
- [官方资料 2](https://docs.oracle.com/en/java/javase/25/docs/api/java.net.http/java/net/http/HttpClient.html)
- [官方资料 3](https://www.rfc-editor.org/rfc/rfc9110.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
