---
id: S-JAVA-01
title: Java 类型、集合与金额建模
module: java-production-engineering
level: senior
frequency: 5
java_version: "21 / 25"
reviewed_at: "2026-11-23"
tags: ["java", "collections", "generics", "money"]
status: published
code_refs: [examples/java-payment]
sources:
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/math/BigDecimal.html
  - https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/Map.html
  - https://docs.oracle.com/javase/specs/jls/se25/html/jls-8.html
---

# Java 类型、集合与金额建模

## 30 秒版

> 先定义值的含义，再选择 Java 类型。资金接口用十进制字符串表达原子单位；业务对象保持不可变，集合键遵守稳定的 equality/hashCode。`record`、泛型和线程安全集合都不能替代业务不变量。

## 从一个请求追到数据库

实战请求为 `{"idempotencyKey":"order-42","amount":"30"}`，币种固定为本地 `LABUSD`。
`amount` 表示 30 个原子单位，不是带小数的展示金额。边界先验证 JSON token 类型，再检查规范表示与范围，最后转换成 `long`。

| 层 | 接受的值 | 必须拒绝 |
|---|---|---|
| JSON | 字符串 `"30"` | 数字 `30`、小数、null |
| 语法 | `[1-9][0-9]{0,18}` | 前导零、正负号、指数、空格 |
| 业务 | 1 到 10^18 | 零、负数、越界 |
| 存储 | PostgreSQL bigint + CHECK | 绕过 Java 校验的非法写入 |

只有下界/上界还不够：转账相加可能溢出。多币种服务还必须把币种、精度、舍入规则加入值对象和幂等指纹；本例固定币种以压缩实验范围。

```java
record Money(String currency, long atomicUnits) {
    Money {
        if (!"LABUSD".equals(currency) || atomicUnits < 0) {
            throw new IllegalArgumentException("invalid money");
        }
    }
    Money plus(Money other) {
        if (!currency.equals(other.currency)) throw new IllegalArgumentException("currency mismatch");
        return new Money(currency, Math.addExact(atomicUnits, other.atomicUnits));
    }
}
```

这是说明片段；实际入口见 `AtomicAmount`，它要求正数且限制为 10^18。不要把展示层 `double` 的结果转成金额再“修复精度”。

## BigDecimal 与集合中的等价关系

`new BigDecimal("1.0")` 和 `new BigDecimal("1.00")` 数值比较相等，但 `equals` 不相等。
因此 HashMap 中可以有两个键，而按自然顺序比较的 TreeSet 只保留一个。必须先确定业务需要“数值等价”还是“表示等价”。

展示金额转原子单位时，可以先从字符串构造 BigDecimal，再按资产精度做精确转换：

```java
long atomic = new BigDecimal("12.34").movePointRight(2).longValueExact();
```

小数超过约定精度应拒绝，还是在何处用何种模式舍入，需要产品契约明确；不要在通用工具类中静默截断。

## 类型系统与集合的生产选择

- 泛型约束编译期调用，类型擦除后不能依赖 `List<String>` 与 `List<Integer>` 的运行时类型区分。反序列化要携带完整泛型信息。
- `record` 自动提供组件访问与值比较，但组件若为可变 List，仍可间接变化；构造时做防御性复制，必要时连元素也做不可变建模。
- HashMap 不承担并发协调；ConcurrentHashMap 的单次操作安全，不代表“先查余额，再扣款”整体原子。
- 集合中作为键的字段改变后，可能再也找不到原条目；领域 ID 应使用不可变 UUID/字符串。
- `Optional` 适合表达返回值缺失；数据库 NULL、JSON 缺字段、空集合是不同语义，应在 DTO 映射处决定。

## 反模式与排查

发现幂等键“相同但命中不了”，先对比原始输入、规范表示、商户范围和持久化指纹，再检查 Map 实现。发现金额差一分，沿输入→转换→汇总→展示逐层记录规则，不在对账末端直接抹平差额。

## 深挖问答

**record 能自动保证线程安全吗？** 只能保证组件引用本身不被重新赋值；可变组件的共享访问仍需约束。资金状态最终由数据库事务与约束保护。

**为什么金额不直接声明为 String 再交给 Jackson？** 某些转换配置可能接受数字并转成字符串。本例先接收 Object，要求原始 token 为字符串，HTTP harness 还会提交数字 token 验证它被拒绝。

**为什么不把所有值都换成 BigDecimal？** 数据类型解决表示能力；范围、资产精度和跨系统编码仍需契约。固定原子单位在本例中更容易核对守恒。

## 可运行证据

`LanguageConcurrencyTest` 验证规范金额边界、BigDecimal 在 HashMap/TreeSet 中的行为；真实 HTTP 校验见实战 harness。延伸到[Go/Java 契约](S-JAVA-14-go-java-contracts-migration.md)与[支付预占](S-JAVA-15-payment-reservation-lab.md)。

## 来源与版本边界

- [官方资料 1](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/math/BigDecimal.html)
- [官方资料 2](https://docs.oracle.com/en/java/javase/25/docs/api/java.base/java/util/Map.html)
- [官方资料 3](https://docs.oracle.com/javase/specs/jls/se25/html/jls-8.html)

本专题以 JDK 25 为主线，示例以 `--release 21` 编译并保留 JDK 21 兼容验证。具体运行版本与证据范围见[实战项目](S-JAVA-15-payment-reservation-lab.md)。
