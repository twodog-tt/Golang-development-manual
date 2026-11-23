# Java 支付订单与资金预占实战

配套 [16 篇 Java 语言与生产工程](../../docs/topics/23-java-production-engineering/index.md)。Spring Boot 服务使用真实 PostgreSQL，验证订单幂等、并发预占、终态竞争、事务回滚和 Outbox 崩溃恢复；Go 标准库客户端实际调用 Java API。

这是本地 `LABUSD` 模型：每个商户初始 100 个原子单位。没有真实付款渠道、完整复式账本、Kafka broker、邮件发送或生产身份平台。

## 一键验证

需要完整 **JDK 25**（含 javac/jcmd/jfr）、Docker、**Go 1.24.2+**、Python 3.10+。首次运行需要网络下载 Maven 与依赖；已有工具不会被重新配置。

```bash
cd examples/java-payment
export JAVA_HOME=/你的/JDK25/目录
docker pull postgres:17-alpine
python3 verify.py --report /tmp/java-payment/java25.json
```

兼容验证使用同一命令并指定另一个 JDK：

```bash
python3 verify.py --java-home /你的/JDK21/目录 --report /tmp/java-payment/java21.json
```

运行器创建带专属名称的 PostgreSQL 容器/卷、随机回环端口、随机密码和 token、独立 SQLite 消费者及真实 JVM。只操作本次创建的资源；成功或失败都会清理。数据库配置在连接前限制为回环地址与 `java_lab_*` 库名。

报告先删除旧文件，待测试和清理全部成功后才写 `passed`；失败日志保存在被 Git 忽略的 `.run/last-failed-java.log`。临时诊断文件结束时删除，报告保留文件大小作为采集门禁证据。

## 固定构建入口

- Spring Boot **4.2.0**；`java.version=21`，以 release 21 编译，分别用 JDK 25/21 构建和运行。
- Maven Wrapper 固定 **3.9.11** 与分发包 SHA-256；依赖版本由明确的 Boot parent 管理。
- `postgres:17-alpine` 标签可能更新，报告记录本次 image ID；严格跨机器复现应进一步固定架构对应 digest。
- 本地报告：[Java 25](local-verification-java25.json)、[Java 21](local-verification-java21.json)。报告的源码摘要覆盖本目录源码/配置/脚本（不含 README、JSON 报告和构建/临时产物），不能用于宣称任意后续修改仍已通过。

```bash
./mvnw -B -ntp test  # 6 项无外部服务的语言/并发测试
```

完整运行器执行 `clean verify -Pintegration`，另跑 6 项真实 PostgreSQL `PaymentIT`。直接执行 integration profile 需要运行器提供的隔离库环境变量；缺失时报错，不静默跳过。

## 状态与资金规则

```text
RESERVED -> CAPTURED 或 RELEASED
available + reserved + captured = opening_balance
(merchant, idempotency_key) 唯一，并绑定同一金额/固定币种
每个成功状态变化只产生一个稳定的 paymentId:STATE 事件
```

相同业务键/金额返回原订单；相同键改金额冲突。同一终态动作可重复，相反终态冲突。金额只接受 1～10^18 的规范十进制字符串，拒绝数字 token、零、前导零、小数、指数与空格。

订单、账户和 Outbox 在同一数据库事务提交。发布器短事务领取后再发 HTTP，不持数据库行锁等待网络；租约 token 保护确认，不能消除重复投递。永久错误或达到 5 次尝试后进入 blocked，不无限重试。

## 接口与身份

| 接口 | 身份 | 行为 |
|---|---|---|
| `POST /payments` | 商户 token | `{"idempotencyKey":"order-42","amount":"30"}` |
| `GET /payments/by-key?key=order-42` | 商户 token | 查该商户原订单 |
| `GET /payments/{id}` | 商户 token | 跨商户返回 404 |
| `POST /payments/{id}/capture` | 商户 token | 确认全额预占 |
| `POST /payments/{id}/release` | 商户 token | 全额释放 |
| `GET /account` | 商户 token | 字符串形式余额 |
| `POST /internal/dispatch` | 内部 token | 手动发布一条 Outbox |
| `GET /actuator/health` | 本地公开 | 最小健康状态 |

认证使用 `Authorization: Bearer <token>`。alpha、beta 与内部 token 不同，商户不由请求体指定。没有实现 OAuth2、TLS、令牌轮换或公开服务的安全链。

运行器负责设置 `LAB_JDBC_URL`、`LAB_DB_USER/PASSWORD`、`LAB_TOKEN_ALPHA/BETA`、`LAB_INTERNAL_TOKEN`、`LAB_CONSUMER_URL/TOKEN`、`LAB_PORT`。手动启动只应使用独立本地 `java_lab_*` 数据库，不能将实验 schema 初始化脚本用于现有业务库。

## 验证矩阵

| 层 | 实验 |
|---|---|
| 语言/并发 | 金额与 BigDecimal 集合语义；latch 发布；原子递增；有限队列拒绝；CompletableFuture 取消不终止供应者；虚拟线程许可归还 |
| 数据库 | 8 路同键只预占一次；两笔 70 竞争 100；capture/release 竞争；商户隔离；Outbox 插入故障整体回滚；代理自调用与 checked exception 规则 |
| HTTP | 非规范金额、未知字段、认证与授权、同键变参冲突、内部发布权限 |
| 提交回包未知 | 代理收到上游已提交响应后阻断，调用方超时；按原键查询/重试仍是原 UUID |
| 消费回包未知 | SQLite 已提交 Inbox/通知后断开回包，重投不重复本地效果 |
| 真 JVM 崩溃 | 2xx 后、Outbox 确认前 `Runtime.halt(86)`；同库重启、租约恢复、通知不重复 |
| 互操作/诊断 | Go 创建/查询；jcmd 线程/NMT/JFR；SIGTERM 限时退出；故障后账户守恒 |

12 项 JUnit 都要求存在且无失败/错误/跳过，端到端场景另在报告逐项记录。故障开关 `LAB_CRASH_AFTER_ACCEPT` 还要求 `LAB_ALLOW_FAULTS=true`；只有运行器的特定进程启用。

## 源码阅读顺序与边界

`PaymentApi` → `AtomicAmount` → `PaymentService` → `schema.sql` → `OutboxPublisher` → `PaymentIT` → `verify.py` → `client/main.go`。

代码不包含 Redis、MyBatis/JPA、Kafka broker、指标收集后端或容器应用部署；对应文章讲解接入差异，未冒充已运行组件。SIGTERM 实验检查进程按预算退出，不是编排器滚动发布验收；诊断文件非空不等于已定位性能根因。

HTTP 回包丢失发生在服务端已提交之后，不覆盖数据库 COMMIT 协议中断。SQLite notification 是本地事实，不能证明外部邮件、付款或跨系统 exactly once。多币种、多账户转账、部分确认/退款、预占到期、HA 与生产迁移需单独建模验证。
