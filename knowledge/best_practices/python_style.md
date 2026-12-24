# Python 代码风格与最佳实践

## 命名规范

- 函数 / 变量用 `snake_case`，类用 `PascalCase`，常量用 `UPPER_SNAKE_CASE`。
- 私有成员用单下划线前缀 `_private`，避免使用双下划线（会触发名称改写）。
- 布尔变量用 `is_` / `has_` 前缀表达语义，如 `is_active`、`has_permission`。

## 类型注解

- 公共函数签名应标注参数与返回值类型，便于静态检查与 IDE 提示。
- 可空值用 `Optional[T]` 或 `T | None` 表达，不要依赖隐式 `None`。
- 复杂类型用 `TypeAlias` 或 `TypedDict` 命名，提升可读性。

## 异常处理

- 捕获具体异常（`except ValueError`），不要裸 `except:`。
- 不要吞异常：`except Exception: pass` 会掩盖真实 bug。
- 资源（文件、连接、锁）用 `with` 上下文管理器，确保释放。

## 可变默认参数（易错）

- 函数默认参数不要用可变对象（list / dict），否则多次调用之间会共享同一份状态。
- 正确做法：默认值设为 `None`，函数体内再创建新对象。

## 惯用法

- 优先用推导式、`enumerate`、`zip`，少写手动索引循环。
- 循环内拼接字符串改用 `list + ''.join()` 或 f-string，避免 `+=`。
- 与 `None` 比较用 `is`，比较值用 `==`。
- 用 `dict.get(key, default)` 或 `key in dict` 处理可能缺失的键。
