# AI 工具使用记录与反思

> 本文档真实记录「小苏」AI 助手项目开发过程中 AI 工具的使用情况，包括哪些环节用了 AI、AI 生成的代码哪里可用、哪里必须修改、以及一次 AI 带沟里的真实经历。

---

## 一、使用了哪些 AI 工具

| 工具 | 使用环节 | 使用频率 |
|------|----------|----------|
| **Claude Code** | 代码生成、架构设计、调试、文档编写 | 高频，全程使用 |
| **Cursor IDE** | 代码补全、重构建议 | 中低频，复杂逻辑验证 |

---

## 二、具体例子：AI 生成 vs 我修改

### 场景：钉钉机器人异步处理架构

#### 1. 我给 AI 的 Prompt

```
我需要做一个钉钉机器人，用户发消息过来，我调用 LLM 处理后回复。
但是钉钉的消息回调有超时限制，不能同步等 LLM 返回。
请给我一个异步处理的架构设计，用 FastAPI 实现。

要求：
1. 收到钉钉消息立即返回 ACK，不能阻塞
2. 后台异步调用 LLM
3. LLM 处理完后调用钉钉发消息接口回复用户
4. 要有错误处理和降级机制
```

#### 2. AI 生成的代码（节选）

```python
# AI 生成的版本
from fastapi import FastAPI, BackgroundTasks

app = FastAPI()

async def process_message(user_id: str, content: str):
    # 异步调用 LLM
    result = await llm.chat(content)  # 这里有坑！
    # 回复用户
    await dingtalk.send_message(user_id, result)

@app.post("/api/dingtalk/webhook")
async def webhook(body: dict, background_tasks: BackgroundTasks):
    # 立即返回 ACK
    background_tasks.add_task(
        process_message,
        user_id=body["senderId"],
        content=body["text"]["content"]
    )
    return {"success": True}
```

#### 3. AI 生成的代码哪里能用？

✅ **架构思路是对的**：用 BackgroundTasks 做异步处理，快速返回 ACK，这个方向完全正确  
✅ **接口定义是对的**：Webhook 路径和返回格式符合钉钉要求  
✅ **分层思路是对的**：接收消息和处理消息分离

#### 4. 哪里必须改？为什么？

❌ **问题 1：没有对话记忆管理**

AI 生成的 `process_message` 每次都是全新会话，没有上下文。但笔试要求**多轮对话必须保持上下文**，按用户 ID + 会话隔离。

**我的修改：**
```python
# 加入对话记忆
from xiaosu.core.memory import conv_manager

async def process_message(user_id: str, content: str, conversation_id: str):
    # 1. 记录用户消息
    conv_manager.add_user_message(user_id, conversation_id, content, platform="dingtalk")
    
    # 2. 获取历史上下文
    history = conv_manager.get_conversation_history(user_id, conversation_id)
    
    # 3. 带上下文调用 LLM
    result = await agent_executor.chat(content, history)
    
    # 4. 记录助手回复
    conv_manager.add_assistant_message(
        user_id, conversation_id, result.answer,
        tool_calls=result.tool_calls,
        citations=result.citations,
        platform="dingtalk"
    )
```

❌ **问题 2：没有重试和错误降级**

AI 生成的代码没有任何异常处理。如果 LLM 超时或报错，用户那边就永远收不到回复了，这在笔试里是严重扣分点。

**我的修改：**
```python
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(stop=stop_after_attempt(2), wait=wait_exponential(multiplier=1, min=2, max=10))
async def process_with_retry(user_id: str, content: str, conversation_id: str):
    try:
        # 正常处理逻辑
        return await do_actual_work(user_id, content, conversation_id)
    except Exception as e:
        logger.error(f"处理失败: {e}")
        # 降级回复
        await dingtalk.send_message(
            user_id,
            "抱歉，服务暂时繁忙，请稍后再试。"
        )
        raise
```

❌ **问题 3：@机器人 的消息过滤逻辑**

群聊里不是所有消息都需要处理，只有 @机器人 的才要响应。AI 生成的代码完全没考虑这个。

**我的修改：**
```python
# 解析消息时判断是否被 @
is_robot_mentioned = False
for at_user in body.get("atUsers", []):
    if at_user.get("dingtalkId") == ROBOT_ID:
        is_robot_mentioned = True
        break

# 群聊但没 @ 机器人，直接忽略
if is_group and not is_robot_mentioned:
    return {"success": True}
```

---

## 三、一次 AI 把我带沟里的经历

### 背景：ChromaDB 多线程问题

我问 AI："FastAPI 中怎么初始化 ChromaDB 连接，要支持并发请求？"

### AI 给的错误方案

```python
# AI 说这样就行，放在 lifespan 里
@asynccontextmanager
async def lifespan(app: FastAPI):
    # 初始化 ChromaDB
    vector_store = VectorStore(persist_directory="./data/chroma")
    app.state.vector_store = vector_store
    yield
```

我照着写了，测试单个请求没问题，就提交了。

### 问题是怎么发现的？

压测的时候，并发 5 个请求就崩了，报错：
```
RuntimeError: can't register atexit after shutdown
```

而且偶发死锁，服务直接卡住。这要是面试的时候现场演示就凉了。

### 问题根因

查了 ChromaDB 的官方文档和 GitHub issue 才发现：
1. ChromaDB 的客户端不是线程安全的
2. 每个请求必须用独立的 client，不能全局共享一个实例
3. AI 给的方案在单请求测试时完全正常，并发必挂

### 我怎么收拾的？

```python
# 修改为每个请求创建独立客户端，用连接池模式
class VectorStore:
    def __init__(self, persist_directory: str):
        self.persist_directory = persist_directory
        # 不在这里创建 client
    
    def _get_client(self):
        # 每次操作时创建新的 client
        return PersistentClient(path=self.persist_directory)
    
    async def search(self, query: str, top_k: int = 5):
        client = self._get_client()  # 每个请求独立
        collection = client.get_collection(self.collection_name)
        # ... 执行搜索
```

### 教训总结

1. **AI 给的"看起来简单"的方案，往往在并发时埋坑**
2. **单测通过不代表生产可用**，一定要做并发测试
3. **AI 生成的代码一定要看官方文档验证**，尤其是数据库和客户端
4. AI 经常会忽略线程安全、连接池这类"高级"问题，因为它训练数据里大多是 Hello World 级别的例子

---

## 四、我怎么验证 AI 生成的代码？

### 1. 单元测试兜底
- 所有核心逻辑必须写单元测试
- 尤其是工具调用、RAG 检索这类容易出问题的地方
- Mock 模式下不依赖真实 API，可以全量跑

### 2. 边界 Case 测试
- 空消息、超长消息
- 网络超时、API Key 无效
- 并发请求
- 异常输入

### 3. 真实场景跑通
- 用钉钉真实发消息测 10 轮对话
- 真实上传删除文档
- 真实切换模型验证

### 4. 代码 Review 清单
每次 AI 生成代码后，我会对照这个清单：
- [ ] 是否处理了 None 和异常情况？
- [ ] 有没有硬编码的魔法值？
- [ ] 并发情况下是否安全？
- [ ] 日志打印是否完整？
- [ ] 参数校验有没有做？
- [ ] 注释是否清楚？

---

## 五、如果再做一遍，我怎么优化 AI 的使用？

### 1. 让 AI 先写测试，再写实现
这次是先写代码再补测试，下次反过来。TDD 方式用 AI，质量会更高。

### 2. 给 AI 更具体的约束
之前总是问"给我写个 XX"，下次应该说：
```
给我写一个 XX，满足：
1. 单文件不超过 300 行
2. 必须包含重试和降级逻辑
3. 必须有类型注解
4. 附带 5 个单元测试用例
5. 不使用任何第三方额外依赖
```

约束越具体，AI 生成的代码改得越少。

### 3. 让 AI 当 Reviewer，不是 Coder
关键架构自己定，让 AI 当评审：
"你看我这个设计有什么问题？可能存在什么隐患？"

这样既能发挥 AI 的广度，又能避免被它带沟里。

### 4. 复杂逻辑拆成小步
不要让 AI 一次性生成整个模块，拆成 3-5 个小步骤，每一步验证对了再继续。这次 ChromaDB 要是拆开来，问题早发现了。

---

## 总结

AI 是非常好的"编程副驾"，但绝不能当"自动驾驶"用。

| AI 的强项 | AI 的弱项 |
|-----------|-----------|
| 快速生成样板代码 | 并发安全、线程安全 |
| 熟悉各种 API 用法 | 边界条件、异常处理 |
| 提供架构思路 | 深度逻辑推理 |
| 写文档和注释 | 业务理解 |

**最佳实践：我定架构和方向，AI 帮我填细节，写完我做 Code Review 和测试。**

永远要记住：AI 写的代码，出了 Bug 是你担责。
