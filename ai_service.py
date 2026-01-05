import torch
from transformers import AutoTokenizer, AutoModel
from typing import Dict, List, Optional, Tuple
import json
import re
import time
from config import config

class ChatGLMService:
    """ChatGLM3-6B AI服务"""
    
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.device = config.MODEL_DEVICE
        self.is_loaded = False
        self.load_time = None
        
        if config.AI_ENABLED and not config.MOCK_AI_MODE:
            self.load_model()
        else:
            print("AI服务: 使用模拟模式")
    
    def load_model(self):
        """加载ChatGLM3-6B模型"""
        try:
            print("正在加载ChatGLM3-6B模型...")
            start_time = time.time()
            
            # 设置设备
            if self.device == "cuda" and not torch.cuda.is_available():
                print("CUDA不可用，切换到CPU模式")
                self.device = "cpu"
            
            device_map = "auto" if self.device == "cuda" else "cpu"
            
            # 加载tokenizer
            print(f"从 {config.MODEL_PATH} 加载tokenizer...")
            self.tokenizer = AutoTokenizer.from_pretrained(
                config.MODEL_PATH,
                trust_remote_code=True
            )
            
            # 加载模型
            print(f"从 {config.MODEL_PATH} 加载模型...")
            self.model = AutoModel.from_pretrained(
                config.MODEL_PATH,
                trust_remote_code=True,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                device_map=device_map
            )
            
            if self.device == "cuda":
                self.model = self.model.half().cuda()
            else:
                self.model = self.model.float()
            
            self.model = self.model.eval()
            self.is_loaded = True
            self.load_time = time.time() - start_time
            
            print(f"ChatGLM3-6B模型加载成功！耗时: {self.load_time:.2f}秒")
            print(f"设备: {self.device}")
            
        except Exception as e:
            print(f"模型加载失败: {e}")
            print("将使用模拟AI模式")
            self.is_loaded = False
            self.model = None
            self.tokenizer = None
    
    def parse_natural_language(self, text: str) -> Dict:
        """
        从自然语言文本解析任务信息
        
        示例: "明天下午3点要开项目会议，这是高优先级任务"
        返回: {
            "title": "开项目会议",
            "description": "明天下午3点的项目会议",
            "priority": "high",
            "tags": ["会议", "项目"]
        }
        """
        if not self.is_loaded or config.MOCK_AI_MODE:
            return self._mock_parse_task(text)
        
        try:
            # 构造prompt（提示词工程）
            prompt = f"""你是一个专业的任务管理助手。请从用户输入中提取任务信息。

用户输入: "{text}"

请提取以下信息并返回JSON格式:
1. title: 简短的任务标题
2. description: 详细的任务描述（包含时间等信息）
3. priority: 从low/medium/high中选择
4. tags: 2-3个相关标签的列表

示例:
输入: "明天下午3点要开项目会议，这是高优先级任务"
输出: {{"title": "开项目会议", "description": "明天下午3点的项目会议", "priority": "high", "tags": ["会议", "项目"]}}

现在请处理上面的用户输入，只返回JSON，不要其他文字。"""
            
            # 调用模型
            response, _ = self.model.chat(
                self.tokenizer,
                prompt,
                history=[],
                max_length=config.MODEL_MAX_LENGTH,
                temperature=config.MODEL_TEMPERATURE,
                top_p=0.9
            )
            
            # 提取JSON
            task_data = self._extract_json(response)
            if task_data:
                return task_data
            else:
                print("AI返回格式错误，使用模拟模式")
                return self._mock_parse_task(text)
                
        except Exception as e:
            print(f"AI解析失败: {e}")
            return self._mock_parse_task(text)
    
    def suggest_tags(self, text: str, max_tags: int = 3) -> List[str]:
        """根据文本内容建议标签"""
        if not self.is_loaded or config.MOCK_AI_MODE:
            return self._mock_suggest_tags(text)
        
        try:
            prompt = f"""请为以下任务描述生成{max_tags}个相关标签:

任务描述: "{text}"

标签应该是简短、相关的关键词，用逗号分隔。
例如: 如果任务是"完成Python作业"，标签可以是: 学习,编程,Python,作业

请直接返回标签，用逗号分隔，不要其他文字。"""

            response, _ = self.model.chat(
                self.tokenizer,
                prompt,
                history=[],
                max_length=200,
                temperature=0.5
            )
            
            # 清理响应
            tags = [tag.strip() for tag in response.replace('，', ',').split(',') if tag.strip()]
            return tags[:max_tags] if tags else self._mock_suggest_tags(text)
            
        except Exception as e:
            print(f"AI标签建议失败: {e}")
            return self._mock_suggest_tags(text)
    
    def break_down_task(self, task_description: str) -> List[str]:
        """将复杂任务分解为子任务"""
        if not self.is_loaded or config.MOCK_AI_MODE:
            return self._mock_break_down_task(task_description)
        
        try:
            prompt = f"""请将以下复杂任务分解为具体的子任务:

复杂任务: "{task_description}"

请返回3-5个具体的、可执行的子任务步骤，用JSON数组格式。
例如: ["第一步: 设计UI界面", "第二步: 编写后端API", "第三步: 前端开发"]

只返回JSON数组，不要其他文字。"""

            response, _ = self.model.chat(
                self.tokenizer,
                prompt,
                history=[],
                max_length=config.MODEL_MAX_LENGTH,
                temperature=0.4
            )
            
            # 提取JSON数组
            match = re.search(r'\[.*\]', response, re.DOTALL)
            if match:
                try:
                    subtasks = json.loads(match.group())
                    return subtasks if isinstance(subtasks, list) else self._mock_break_down_task(task_description)
                except:
                    pass
            
            return self._mock_break_down_task(task_description)
                
        except Exception as e:
            print(f"AI任务分解失败: {e}")
            return self._mock_break_down_task(task_description)
    
    def analyze_task_content(self, text: str) -> Dict:
        """分析任务内容，提供更多信息"""
        if not self.is_loaded or config.MOCK_AI_MODE:
            return self._mock_analyze_task(text)
        
        try:
            prompt = f"""分析以下任务内容:

任务: "{text}"

请分析:
1. 预估所需时间（小时）
2. 难度等级（easy/medium/hard）
3. 所需技能或资源
4. 是否包含时间敏感信息

以JSON格式返回，包含字段: estimated_time, difficulty, required_skills, has_deadline

只返回JSON，不要其他文字。"""

            response, _ = self.model.chat(
                self.tokenizer,
                prompt,
                history=[],
                max_length=300,
                temperature=0.3
            )
            
            analysis = self._extract_json(response)
            return analysis if analysis else self._mock_analyze_task(text)
                
        except Exception as e:
            print(f"AI任务分析失败: {e}")
            return self._mock_analyze_task(text)
    
    def _extract_json(self, text: str) -> Optional[Dict]:
        """从文本中提取JSON"""
        try:
            # 尝试直接解析
            return json.loads(text.strip())
        except:
            pass
        
        # 尝试提取JSON对象
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
        
        return None
    
    # === 模拟方法（由于本地模型无法被找到，设置该模拟方法）===
    
    def _mock_parse_task(self, text: str) -> Dict:
        """模拟解析任务"""
        # 简单的关键词匹配
        priority = "medium"
        if any(word in text.lower() for word in ["紧急", "重要", "马上", "高优先级", "urgent"]):
            priority = "high"
        elif any(word in text.lower() for word in ["不急", "有空", "低优先级", "low"]):
            priority = "low"
        
        # 生成标题
        title = text[:30].strip()
        if len(text) > 30:
            title += "..."
        
        # 生成标签
        tags = []
        tag_keywords = {
            '工作': ['会议', '项目', '报告', '工作', '办公'],
            '学习': ['学习', '作业', '课程', '读书', '考试'],
            '生活': ['购物', '家务', '健身', '约会', '旅行'],
            '个人': ['目标', '计划', '习惯', '健康', '成长']
        }
        
        for tag, keywords in tag_keywords.items():
            if any(keyword in text for keyword in keywords):
                tags.append(tag)
        
        if not tags:
            tags = ['其他']
        
        return {
            "title": title,
            "description": text,
            "priority": priority,
            "tags": tags[:3]
        }
    
    def _mock_suggest_tags(self, text: str) -> List[str]:
        """模拟标签建议"""
        mock_tags_sets = [
            ['工作', '项目', '会议'],
            ['学习', '作业', '个人成长'],
            ['生活', '健康', '日常'],
            ['紧急', '重要', '高优先级']
        ]
        import random
        return random.choice(mock_tags_sets)
    
    def _mock_break_down_task(self, task_description: str) -> List[str]:
        """模拟任务分解"""
        return [
            f"第一步: {task_description[:20]}...",
            "第二步: 执行具体操作",
            "第三步: 检查完成情况",
            "第四步: 总结和反思"
        ]
    
    def _mock_analyze_task(self, text: str) -> Dict:
        """模拟任务分析"""
        import random
        return {
            "estimated_time": random.choice([1, 2, 4, 8, 16]),
            "difficulty": random.choice(["easy", "medium", "hard"]),
            "required_skills": ["基本执行能力"],
            "has_deadline": "不确定"
        }


# 单例模式，全局AI服务实例
_ai_instance = None

def get_ai_service() -> ChatGLMService:
    """获取AI服务实例（单例模式）"""
    global _ai_instance
    if _ai_instance is None:
        _ai_instance = ChatGLMService()
    return _ai_instance


# 测试代码
if __name__ == "__main__":
    ai = get_ai_service()
    
    # 测试自然语言解析
    test_text = "明天下午3点要开项目会议，这是高优先级任务"
    print(f"测试文本: {test_text}")
    
    result = ai.parse_natural_language(test_text)
    print(f"解析结果: {json.dumps(result, ensure_ascii=False, indent=2)}")
    
    # 测试标签建议
    tags = ai.suggest_tags(test_text)
    print(f"建议标签: {tags}")
    
    # 测试任务分解
    complex_task = "开发一个完整的任务管理系统"
    subtasks = ai.break_down_task(complex_task)
    print(f"任务分解: {subtasks}")