# RAG 向量数据源与多基线架构 — 问答纪要

> 记录项目 RAG 引擎（Phase 2）设计阶段的三轮问答：向量数据的来源、它在代码评审中的角色、以及多开发者多基线（base commit）场景下索引的存储与读取方式。

---

## Q1：向量化数据的来源是 git，还是本地文件？

### 问题

当前的向量化数据是从哪里来的？是直接从 git 拉取，还是读取本地文件？

### 解答

**当前实现读的是本地文件系统，不涉及任何 git。**

`indexer.py` 的数据来源就两处：

```python
def _walk_files(self, repo: Path) -> list[Path]:
    for path in repo.rglob("*"):        # 遍历本地目录
        ...

def _read_text(self, path: Path) -> str | None:
    return path.read_text(encoding="utf-8")   # 读本地文件内容
```

调用链：

```
index_repo(本地目录路径)
  → Path.rglob() 遍历磁盘文件
  → read_text() 读文件内容
  → sha256(content) 算增量缓存键
  → chunker 分块 → vector_store 入库
```

`rag/` 下四个文件（embedder / chunker / vector_store / indexer）**没有一个 import git**。项目里的 git 只在 `git/client.py`（PyGithub 拿 PR 元信息 + diff 文本）和 `git/diff_parser.py`，与 RAG 向量化数据源无关。

**边界要分清**：

- **现在**：`indexer` 只认「磁盘上有什么」。从 GitHub clone / checkout 的活儿没写，那是 Phase 4 `index_code` 节点（或调用方）的职责。
- **「从 git 对象库直接读」**（bare 镜像 + `blob.data_stream`）：只是讨论过的生产级设计，尚未实现。

---

## Q2：向量来自 main 分支，所有分支共用这份向量？

### 问题

向量库中的向量是根据 main 分支代码向量化而来的；无论开发者在哪个分支开发，代码审核到 RAG 这一步，都依据这些向量来判断。

### 解答

**核心理解正确**：向量库来自 base 分支（通常就是 main）的代码，所有开发者、所有 feature 分支的 review 共享这一份向量；开发者的 feature 分支代码**不进向量库**。

但有三处需要精确化：

#### 精确化 1：是「base commit」，不是「main 的最新代码」

向量取的是**这个 PR 的 base commit（`pr.base.sha`）**，而非 main 当前的 HEAD。

原因：GitHub 给的 diff 是按 `base.sha` 算的。若向量用 main 最新代码，而 PR 是几天前开的、这期间 main 又进了新提交，diff 和向量就基于两个不同版本，检索出来的上下文会错位。

> 向量 = base 分支在 `base.sha` 那一刻的代码，且必须与本 PR 的 diff 对齐。

#### 精确化 2：两条数据通道，别混

一次 review 有两条独立输入通道，向量库只占一条：

```
通道 A（上下文，来自向量库）：
  base(main) 代码 ──向量化──> 向量库 ──RAG 检索──> 作为「上下文」喂给 LLM

通道 B（被审对象，来自 diff，不进向量库）：
  feature 分支改动 ──> diff 文本 ──parse_diff──> DiffChunk ──直接喂给 LLM
```

开发者的改动走**通道 B（diff）**，从头到尾不经过向量化。向量库里只有「改动前的既有代码」，用来回答「改动周围的代码长什么样、这个函数被谁调用、这个类继承了谁」。

#### 精确化 3：向量提供的是「上下文」，不是「判断」

- **向量 / RAG**：只负责**检索**，把相关的既有代码片段捞出来。
- **判断**（有无 bug、是否安全）：由 **LLM** 做。它的输入 = `DiffChunk（通道 B）+ RAG 检索到的上下文（通道 A）`，产出 ReviewFinding。

RAG 是「给 LLM 补料」的，不直接产出结论。

#### 推论

正因所有 review 共享同一份 base 代码向量，索引才按 repo（严格说按 base commit）复用，而非每个 PR、每个开发者各建一份——这也是索引能缓存、并发能安全的前提。

---

## Q3：多开发者 base 不同，索引怎么存、怎么读？

### 问题

agent 跑在公司服务器上，不能保证每个开发者的 PR 基线是同一个节点（例如两个开发者对应 main@k，另两个对应 main@j）。向量库的索引怎么存、怎么读？

### 解答

一句话：**存，按 blob（文件内容）存；读，按 commit 过滤读。**

#### 存：不按 commit 存副本，按「文件内容」存一份共享索引

git 的 blob 寻址：**文件内容没变，blob 的 sha 就不变**。因此：

- main@k 和 main@j 之间，只有中间几个提交改动的文件不同，其余文件的 blob 完全一样。
- 向量库按 blob 存（一个文件内容 → 一个向量），k 和 j 共享的部分**只存一份，不重复**。

```
共享向量库（不分 commit）：
  doc id   = blob_sha（文件内容 hash）
  metadata = { blob_sha, path, language, start_line, end_line }
```

存储量 ≈ main@k 全量 +（k→j 之间变化文件的 blob），而非 2 份全量。开发者再多、base 再分散，只要是同一 repo，重叠内容都只存一次。

#### 读：每个 PR 用自己的 base.sha 当「过滤器」

「这个 PR 该看到哪些代码」由 base.sha 决定，但**不靠另存一份索引**，而是靠过滤：

```python
# 1. 从 git 拿这个 PR 的 base commit 的文件清单（便宜，git 树本身去重）
blob_set = {blob_sha for path, blob_sha in ls_tree(base_sha)}

# 2. 检索时限定「只返回属于这个 commit 的 blob」
docs = store.similarity_search(
    query,
    where={"blob_sha": {"$in": list(blob_set)}}
)
```

#### 具体例子（k 与 j 相差 10 个文件）

| 动作 | 发生什么 |
|------|---------|
| 建索引 | 全量 embed main@k；再 embed k→j 变化的 10 个文件，其余全复用 |
| A/B 审 PR（base=k） | `ls-tree k` 拿 blob 集合 → 过滤检索 → 只看到 k 版本代码 |
| C/D 审 PR（base=j） | `ls-tree j` 拿 blob 集合 → 过滤检索 → 只看到 j 版本代码 |
| A 与 C 并发 | 读同一共享库 + 各自 git 对象，**无 checkout、无写冲突** |

四个开发者、两个不同 base、并发审，各看各的 commit 版本，向量却只存一份重叠内容。

#### 唯一要正视的成本

`$in` 过滤在 blob 集合上千个时对 Chroma 有负担，缓解办法（按需选）：

1. 代码评审通常无需搜全仓库——按 diff 涉及的文件用 `path` 前缀窄化过滤。
2. 或先检索 top-N，再后过滤掉不在 `blob_set` 里的结果。

#### 落地路径（分步，别一步到位）

- **现在（Phase 2 验证）**：一个 collection、索引本地 checkout 目录，够演示「索引→检索」。
- **接 graph 时（Phase 4）**：改成「bare 镜像读对象库 + 按 blob 存 + 按 base.sha 过滤读」。
- **真正上生产**：再加 blob 级 embedding 缓存、collection 淘汰（回收久不用的 base）。

---

## 关键结论汇总

| 问题 | 结论 |
|------|------|
| 向量数据来源 | 当前读**本地文件**，不读 git；clone/checkout 由调用方负责 |
| 向量化对象 | **base 分支在 `base.sha` 的代码**，不是 main 最新、更不是 feature 分支 |
| feature 分支改动 | 走 **diff 通道**直接给 LLM，不进向量库 |
| RAG 的角色 | 提供**上下文**给 LLM，不负责判断 |
| 多 base 的存储 | 按 **blob（文件内容）** 内容寻址，共享去重 |
| 多 base 的读取 | 用 **base.sha 的 blob 集合做过滤**，不另存副本 |

**核心认知**：base commit 不可变 → 索引按内容寻址（blob 级）复用；commit 只是检索时的一个过滤条件，不是存储副本。
