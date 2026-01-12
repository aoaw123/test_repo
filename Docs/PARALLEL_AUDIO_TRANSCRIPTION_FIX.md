# 语音转录次序混乱问题修复

## 问题描述

在一次聊天中发送多个语音时，返回的翻译数组次序出现混乱，不符合用户发送的顺序。

### 原始问题示例

**用户请求顺序：**
1. `音频1.mp3` - "发张图片给我，公司的图片"
2. `音频2.mp3` - "公司环境的照片" 
3. "可以吗" (文本)
4. `音频3.mp3` - "还有你们的地址"

**返回的错误顺序：**
```json
{
    "custom_audio_text": [
        "公司环境的照片。",       // 应该在第2位
        "还有你们的地址。",       // 应该在第4位  
        "",                    // 正确
        "发张图片给我公司的图片。" // 应该在第1位
    ]
}
```

## 根本原因分析

### 问题位置
`nodes.py` 第436行：
```python
audio_map = {msg_idx: text for (msg_idx, _), text in zip(audio_entries, audio_texts)}
```

### 原因说明
1. **假设错误**: 代码假设 `audio_texts` 的顺序与 `audio_entries` 中的URL顺序完全一致
2. **SenseVoice API**: 批量提交时，API返回结果的顺序可能与输入URL顺序不一致
3. **Whisper串行处理**: 即使Whisper串行处理，也可能因网络延迟等因素导致次序不一致

## 解决方案

### 核心思路
使用**带索引的并行处理**，确保结果按原始输入顺序返回，参考了网络文章中关于ChatGPT并行处理的最佳实践。

### 实现细节

#### 1. 新增并行Whisper处理函数
```python
async def _whisper_transcribe_urls_parallel(urls: List[str]) -> List[str]:
    async def transcribe_single_audio(index: int, url: str) -> tuple[int, str]:
        # 处理单个音频，返回(索引, 结果)
        ...
        return (index, transcribed_text)
    
    # 并行执行所有任务
    tasks = [transcribe_single_audio(i, url) for i, url in enumerate(urls)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # 按索引排序，确保顺序正确
    transcriptions = [""] * len(urls)
    for result in results:
        if isinstance(result, tuple) and len(result) == 2:
            index, text = result
            transcriptions[index] = text
    
    return transcriptions
```

#### 2. 新增并行SenseVoice处理函数
```python
async def _sensevoice_transcribe_urls_parallel(urls: List[str], language_code: Optional[str] = None) -> List[str]:
    async def transcribe_single_sensevoice(index: int, url: str) -> tuple[int, str]:
        # 为每个URL单独调用SenseVoice API
        results = await _sensevoice_get_results_meta([url], language_code)
        # 处理结果...
        return (index, parsed_text)
    
    # 类似的并行处理和排序逻辑
    ...
```

#### 3. 更新主入口函数
```python
async def transcribe_audio_urls(urls: List[str]) -> List[str]:
    # SenseVoice优先，使用并行版本
    if dashscope_api_key and _ensure_dashscope_loaded():
        results = await _sensevoice_transcribe_urls_parallel(urls, language_code=language_hint)
        return results
    
    # Whisper回退，也使用并行版本
    return await _whisper_transcribe_urls_parallel(urls)
```

### 技术优势

1. **并行处理**: 多个音频同时转录，显著提升处理速度
2. **顺序保证**: 通过索引排序确保结果与输入顺序一致
3. **错误处理**: 异常情况下仍能保证数组长度和位置对应
4. **向后兼容**: 保持现有API接口不变

## 测试验证

### 测试脚本
创建了 `test_parallel_audio_transcription.py` 进行验证：

1. **消息索引映射测试**: 验证audio_map构建逻辑
2. **并行处理顺序测试**: 模拟多轮并行处理，确保每次顺序一致

### 测试结果
```
✅ [测试] 消息索引映射正确!
✅ [测试] 第 1 轮顺序正确!
✅ [测试] 第 2 轮顺序正确!
✅ [测试] 第 3 轮顺序正确!
🎉 所有测试完成!
```

## 修复后的预期效果

### 用户请求
```json
{
    "messages": [
        {"content": "音频1.mp3", "type": "human"}, // 发张图片给我，公司的图片
        {"content": "音频2.mp3", "type": "human"}, // 公司环境的照片  
        {"content": "可以吗", "type": "human"},
        {"content": "音频3.mp3", "type": "human"}  // 还有你们的地址
    ]
}
```

### 正确返回顺序
```json
{
    "custom_audio_text": [
        "发张图片给我，公司的图片。",  // 位置1 ✅
        "公司环境的照片。",           // 位置2 ✅
        "",                         // 位置3，非音频 ✅
        "还有你们的地址。"           // 位置4 ✅
    ]
}
```

## 性能对比

| 方案 | 处理模式 | 优势 | 劣势 |
|------|---------|------|------|
| **修复前** | SenseVoice批量 + Whisper串行 | 简单实现 | 顺序不保证、Whisper慢 |
| **修复后** | 两种都并行 | 顺序保证 + 速度快 | 略微复杂 |

## 影响范围

### 直接影响
- `utils.py`: 新增并行处理函数
- `nodes.py`: 无需修改，受益于修复

### 间接影响
- 所有使用语音转录的功能都会受益
- 提升用户体验，特别是多语音场景
- 为未来扩展并行处理奠定基础

## 部署建议

1. **测试环境验证**: 使用真实音频URL测试
2. **性能监控**: 观察并行处理的资源消耗
3. **逐步推广**: 可考虑添加开关控制新旧版本

---

**修复完成时间**: 2025年9月26日  
**技术参考**: [ChatGPT并行处理最佳实践](https://christianbernecker.medium.com/supercharge-your-chatgpt-accelerate-responses-with-parallel-processing-0cae0a961a8d)