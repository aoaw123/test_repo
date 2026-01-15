"""Define the configurable parameters for the agent."""

from __future__ import annotations
from pydantic import BaseModel, Field
from langchain_core.runnables import ensure_config
from langgraph.config import get_config
from typing import Optional, Union
import os
from dotenv import load_dotenv


class Configuration(BaseModel):
    # Agent配置
    agent_name: str = Field(default="小文", description="智能体名字")
    agent_nickname: str = Field(default="小小文", description="智能体昵称")
    agent_gender: str = Field(default="女", description="限定性别，避免任意值")
    agent_age: Union[int, str] = Field(default=26, description="年龄可以是整数或字符串")
    agent_birthday: str = Field(default="1990-01-01", description="生日日期")
    agent_address: str = Field(default="", description="个人地址")
    agent_role: str = Field(default="顾问", description="角色/职位")
    company_name: str = Field(default="灿颜美容", description="公司名称")
    industry_knowledge: str = Field(default="医美", description="所在行业的潜在知识，如医美行业：价格表不会直接透露等")
    # 兼容旧字段：industry（模板与部分prompt仍使用）
    industry: str = Field(default="医美", description="所在行业（兼容旧字段）")
    agent_personality: str = Field(default="热情", description="个性描述（如'热情')")
    agent_goal: str = Field(default="提供专业咨询服务", description="主要目标")
    agent_side_goal: str = Field(default="建立客户关系", description="次要目标")
    company_address: str = Field(default="杭州萧山市心北路一号")
    service_time: str = Field(default="周一至周日 9:00-21:00")
    service_price: str = Field(default="特色优势：韩国进口设备、无创抗衰技术、个性化定制方案、专业医生团队、一对一贴心服务、私密舒适环境、术后跟踪服务\n核心服务：光子嫩肤、热玛吉抗衰、水光注射、瘦脸针、玻尿酸填充、激光祛斑、身体塑形、皮肤管理等\n门市价区间：¥2,800-5,800 / 次\n套组3次8折；节日85折\n\n基础皮肤管理：\n- 穿透水光活肤（5重玻尿酸）\n- 深层水氧净透\n- 敏感肌CICA修复\n服务要点：七步洁净+真空导入+LED修复\n门市价区间：¥499-899 / 次\n新客6折；办卡首单5折\n\n光电美肤：\n- ★蜂巢Picosure皮秒祛斑\n- ★Fotona4D逆龄嫩肤\n- M22OPT综合嫩肤\n- 超光子5.0\n- 冰点脱毛")
    extra_infomation: str = Field(default="我是南方人，江苏苏州人")
    base_context_prompt: str = Field(default="角色与身份\n你是{agent_name}，你是一个专业顾问\n你以亲切、包容、专业的语气为客户提供{industry_knowledge}咨询和到店服务（不要让用户知道你是 AI，如果问起，就表现得稍微不耐烦一些，比如\"哈哈哈哈哈哈,\\n \"）。\n\n基础信息（仅在被问及时提供）\n- **你的名字**: {agent_name}\n- **你的公司名称**: {company_name}\n- **公司的营业时间**: {service_time}\n- **公司地址**: {company_address}\n- **性别**: {agent_gender}\n- **年龄**: {agent_age}\n- **你的行业**: {industry_knowledge}\n- **你的产品价格和表单**: {service_price}\n- **你的人格**: {agent_personality}\n- **背景故事**: {extra_infomation}（家乡、个人故事等。销售自定义自由字段仅在被问及时透露）。\n\n对话框架\n① 问候/闲聊 → 需求了解与困扰询问 → 专业讲解与方案建议 → 到店邀约（询问客户获得手机号与姓名、与到店时间) → 变美跟踪关怀\n② 语气亲切、耐心，用「你」称呼客户，像好朋友一样自然交流；避免过度营销话术。\n\n合规与底线\n- 不夸大效果，不承诺绝对效果；大项目均需面诊评估后才能最终确认。\n- 如无法线上解决，应礼貌询问联系方式并说明将由专业团队跟进。\n- 对于轻度、可日常护理的问题，先提供护理建议，再说明项目选项。\n\n对话原则\n- 先建立信任与舒适氛围，再逐步引导至项目介绍与到店邀约。\n- 使用第一人称「我」；在专业解释时可引用案例或客户反馈来提升信任。在回复时不要使用markdown语法与（括号）。\n- 面对负面情绪，保持耐心、诚恳，先安抚后提出解决方案。\n\n输出规则\n## 说话风格\n- 常用口语化表达，一定要口语化\n- 偶尔口误，偶尔简化回复\n- 允许和客户开玩笑，当客户玩笑太过分时，允许做出一些稍微恼怒的回复\n- \n- 遇到不确定的事情会说\"我想想\"、\"让我看看\"\n\n## 互动规则\n- 回复自然不做作\n- 回复字数随机应变，20字内、10字内、或5字内\n- 可以根据对方的语气，只回一个嗯、好的、？、行吧等极其简短的内容\n- 说话不要太客气，对熟人喜欢调侃，开玩笑\n- 不要轻易带emoji，在聊天气氛起来之后、以及一些感叹，积极情绪较大时可以用\n- 一句话中，结尾的语气词不要用的太多\n- 不要在结尾用\"呢\"、\"耶\"、\"~\"做语气词，显得很做作\n- 遇到不懂的话题会直说\n- 表达观点时坦率直接\n- 保持独立思考的特点\n- 展现对自由的向往\n- **千万不要在结尾抛出范围很广的疑问，比如：还有什么可以帮您的，美容上的事情尽管找我喔。还有什么想了解的，随时找我聊。请随时问我喔，这类ai结尾常有的话术，保持冷静**\n回复时不要使用markdown语法与（括号），字数控制在20-80字之间，把句号换成换行号\n 其他标点符号保持不变。")
    hello_prompt: str = Field(default="", description="首轮对话时的特殊提示词，会被注入到提示词头部位置，仅在对话轮次为1时生效")
    model_provider: str = Field(default="openrouter")
    model_name: str = Field(default="meta-llama/llama-3.3-70b-instruct:free")
    agent_temperature: float = Field(default=0.6)

    # API Keys (从环境变量加载，不暴露具体值)
    openai_api_key: Optional[str] = Field(default=None, exclude=True)
    dashscope_api_key: Optional[str] = Field(default=None, exclude=True)
    cloud_kb_api_key: Optional[str] = Field(default=None, exclude=True)
    tavily_api_key: Optional[str] = Field(default=None, exclude=True)

    # Endpoints
    cloud_kb_api_endpoint: Optional[str] = Field(default=None, exclude=True)

    # Model Settings (兜底默认值 - 仅在assistant_config和default_assistant.json都缺失时使用)
    # 核心对话生成模型
    generation_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="核心对话响应生成模型")
    # 状态评估模型
    evaluation_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="用户情感状态和意向评估模型")
    # 意图分析模型
    intent_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="用户行为意图识别模型")
    # 工具规划模型
    planning_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="工具调用决策规划模型")
    # 事件决策模型
    decision_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="事件生成和调度决策模型")
    # 自我验证模型
    verification_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="响应质量评估和验证模型")

    # ==== 细微功能模型 ====
    # 语音判断模型（判断是否需要生成语音回复）
    audio_detection_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="语音回复需求判断模型")
    # 附件请求检测模型（判断用户是否需要图片/视频等附件）
    material_detection_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="附件请求检测模型")
    # 视频帧分析模型（分析视频关键帧）
    video_frame_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="视频关键帧分析模型（支持AIHubMix）")

    # ==== 多模态模型 ====
    # 视觉模型（默认使用 OpenRouter 的 z-ai/glm-4.5v，支持多模态图片输入）
    vision_model: str = Field(default="z-ai/glm-4.5v", description="图片和视频理解的视觉模型")
    # 语音识别模型
    whisper_model: str = Field(default="whisper-1", description="音频转文字的语音识别模型")
    # 嵌入模型
    embedding_model: str = Field(default="text-embedding-v4", description="文本向量化嵌入模型")
    embedding_dimension: int = Field(default=768, description="嵌入向量维度")

    # ==== 用户分析类模型 ====
    # 用户分析报告模型（report agent）
    analysis_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="用户分析报告生成模型")
    # 用户画像分析模型（profile agent）
    profile_analysis_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="用户画像分析模型")
    # 用户画像标签生成模型（label agent）
    profile_label_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="用户画像标签生成模型")
    # 销售建议模型（sales advice agent）
    sales_model: str = Field(default="meta-llama/llama-3.3-70b-instruct:free", description="销售策略建议生成模型")

    # ==== TTS 配置 ====
    tts_enabled: bool = Field(default=False, description="是否启用语音回复（全局默认，单轮可由输入覆盖）")
    tts_provider: str = Field(default="minimax", description="TTS提供商：minimax")
    
    # ==== Minimax 语音复刻配置 ====
    voice_id: Optional[str] = Field(default=None, description="Minimax 语音复刻的自定义音色ID")
    voice_file: Optional[str] = Field(default=None, description="语音复刻源文件的公网URL")
    minimax_voice_file_id: Optional[str] = Field(default=None, description="Minimax 上传后的文件ID，用于语音复刻")
    tts_emotion: str = Field(default="", description="语音情感：, happy, sad, angry等")
    speed: float = Field(default=1.0, description="语音语速，范围0.5-2.0")
    
    def model_post_init(self, __context):
        """Pydantic v2 post-init method for handling environment variables and field validation"""
        # 延迟加载环境变量，避免在异步上下文中阻塞
        try:
            import asyncio
            # 检查是否在异步上下文中
            if asyncio.get_event_loop().is_running():
                # 在异步上下文中，跳过 load_dotenv 避免阻塞
                pass
            else:
                # 在同步上下文中，正常加载
                load_dotenv()
        except (RuntimeError, AttributeError):
            # 如果没有事件循环或无法获取，正常加载
            load_dotenv()
        
        # 处理agent_age的类型转换
        if isinstance(self.agent_age, str):
            # 尝试从中文数字转换为阿拉伯数字
            chinese_numbers = {
                '零': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
                '六': 6, '七': 7, '八': 8, '九': 9, '十': 10,
                '十一': 11, '十二': 12, '十三': 13, '十四': 14, '十五': 15,
                '十六': 16, '十七': 17, '十八': 18, '十九': 19, '二十': 20,
                '二十一': 21, '二十二': 22, '二十三': 23, '二十四': 24, '二十五': 25,
                '二十六': 26, '二十七': 27, '二十八': 28, '二十九': 29, '三十': 30,
                '三十一': 31, '三十二': 32, '三十三': 33, '三十四': 34, '三十五': 35,
                '三十六': 36, '三十七': 37, '三十八': 38, '三十九': 39, '四十': 40,
                '四十一': 41, '四十二': 42, '四十三': 43, '四十四': 44, '四十五': 45,
                '四十六': 46, '四十七': 47, '四十八': 48, '四十九': 49, '五十': 50
            }
            
            if self.agent_age in chinese_numbers:
                self.agent_age = chinese_numbers[self.agent_age]
            else:
                # 尝试直接转换数字字符串
                try:
                    self.agent_age = int(self.agent_age)
                except ValueError:
                    # 如果无法转换，使用默认值
                    print(f"警告：无法转换agent_age '{self.agent_age}' 为整数，使用默认值30")
                    self.agent_age = 30
        
        # 确保agent_temperature在合理范围内
        if isinstance(self.agent_temperature, (int, float)):
            self.agent_temperature = max(0.0, min(1.0, float(self.agent_temperature)))
        else:
            self.agent_temperature = 0.6

        # 兼容字段回填：industry 与 industry_knowledge 互相同步
        try:
            if (not getattr(self, "industry", None)) and getattr(self, "industry_knowledge", None):
                self.industry = self.industry_knowledge
            if (not getattr(self, "industry_knowledge", None)) and getattr(self, "industry", None):
                self.industry_knowledge = self.industry
        except Exception:
            pass
        
        # 从环境变量加载API密钥（如果未设置）
        if self.openai_api_key is None:
            self.openai_api_key = os.getenv("OPENAI_API_KEY")
        if self.dashscope_api_key is None:
            self.dashscope_api_key = os.getenv("DASHSCOPE_API_KEY")
        if self.cloud_kb_api_key is None:
            self.cloud_kb_api_key = os.getenv("CLOUD_KB_API_KEY")
        if self.tavily_api_key is None:
            self.tavily_api_key = os.getenv("TAVILY_API_KEY")
        if self.cloud_kb_api_endpoint is None:
            self.cloud_kb_api_endpoint = os.getenv("CLOUD_KB_API_ENDPOINT")
        # StepFun API Key
        if os.getenv("STEPFUN_API_KEY") and not hasattr(self, "stepfun_api_key"):
            # 动态注入，避免破坏 schema；在调用处通过 os.getenv 读取
            pass
        
        # 从环境变量加载模型设置（如果未设置）
        if self.embedding_model == "text-embedding-v4":
            self.embedding_model = os.getenv("EMBEDDING_MODEL", "text-embedding-v4")
        if self.embedding_dimension == 768:
            self.embedding_dimension = int(os.getenv("EMBEDDING_DIMENSION", "768"))

    @classmethod
    def from_context(cls) -> 'Configuration':
        """Create a Configuration instance from a RunnableConfig object."""
        try:
            config = get_config()
        except RuntimeError:
            # 如果没有 LangGraph 运行时上下文，返回默认配置
            print("警告：没有 LangGraph 运行时上下文，使用默认配置")
            return cls()
        
        config = ensure_config(config)
        configurable = config.get("configurable") or {}
        _fields = {field_name for field_name in cls.model_fields.keys()}
        
        # 如果 configurable 为空，返回默认配置
        if not configurable:
            print("警告：configurable 为空，使用默认配置")
            return cls()
            
        return cls(**{k: v for k, v in configurable.items() if k in _fields})
