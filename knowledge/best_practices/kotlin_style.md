# Kotlin 代码风格与最佳实践

## 命名规范

- 类 / 接口 / 对象用 `PascalCase`，函数 / 属性用 `camelCase`，常量用 `UPPER_SNAKE_CASE`。
- 测试方法名可以用反引号包裹的可读描述，如 ``fun `should return zero when input is null`()``。
- 工厂函数优先用普通函数命名（`listOf`），少用 `Foo()` 构造器重载魔法。

## 空安全

- 优先用 `?.`、`?:` 和 `let` 处理可空值，避免 `!!`（会抛 NPE）。
- 对可空类型要显式处理，不要依赖隐式非空假设。
- `lateinit` 慎用：只用于依赖注入 / 生命周期回调，访问未初始化属性会抛异常。
- 平台类型（来自 Java 的 `T!`）要显式标注为可空或非空，不要裸用。

## 不可变性

- 优先用 `val` 而非 `var`，让编译器帮你约束可变状态。
- 数据类用 `copy()` 生成修改后的副本，而不是直接改属性。
- 集合优先用只读接口（`List` / `Set` / `Map`），需要修改时再显式用可变版本。

## 函数与参数

- 善用默认参数 + 命名参数，减少构造器 / 函数重载。
- 简单的单表达式函数用表达式体 `fun f() = ...`。
- 函数过长要拆分，保持单一职责。

## 作用域函数

- `let`：对可空值做非空处理、结果转换。
- `apply` / `also`：对象初始化 / 副作用配置。
- `run` / `with`：在对象上下文内计算并返回结果。
- 避免链式嵌套过深的作用域函数，降低可读性。

## 集合操作

- 用 stdlib 的 `map` / `filter` / `firstOrNull` / `any` 代替手写 for 循环。
- 取元素用 `firstOrNull` / `getOrNull`，不要用可能抛异常的 `first` / 下标直接访问。
- `require` / `check` 做参数与状态断言，早失败。

## 异常与资源

- 捕获具体异常，不要裸 `catch (e: Exception)` 后吞掉。
- 资源用 `use` 自动关闭（替代 try / finally）。
- 业务分支优先用返回值 / `Result` / sealed class，少用异常做流程控制。

## 密封类与 when

- 状态 / 结果类型用 `sealed class` / `enum class` 表达，不要用字符串魔法值。
- `when` 表达式要覆盖所有分支，依赖编译器穷尽性检查（sealed class 下）。
- 用 `when` 代替冗长的 if-else 链。

## 协程

- 遵循结构化并发：协程在 `CoroutineScope` 内启动，便于取消与异常传播。
- `runBlocking` 只在顶层入口 / 测试使用，不要在业务代码里阻塞线程。
- 挂起函数用 `suspend` 标记，不要阻塞调用线程。

## 惯用法

- 善用 smart cast：类型判断后自动强转，少写显式 `as?`。
- 字符串模板用 `"$name"`，复杂表达式用 `"${obj.prop}"`。
- 相等性：`==` 是结构性相等（调用 `equals`），`===` 是引用相等，别混用。
- 布尔判断：`if (list.isEmpty())` 而非 `if (list.size == 0)`。
