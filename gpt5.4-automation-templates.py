#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GPT-5.4原生电脑操作脚本模板库
版本：v1.0 | 创建时间：2026年3月18日

本库提供GPT-5.4原生电脑操作的通用脚本模板，涵盖常见办公自动化场景。
所有模板均可直接修改使用，支持Windows/macOS/Linux多平台。

使用前请确保：
1. 已安装Python 3.8+
2. 已获取OpenAI API Key（支持GPT-5.4模型）
3. 根据需求安装相关依赖包
"""

import os
import sys
import json
import time
import base64
from typing import Dict, List, Any, Optional
import subprocess
from pathlib import Path

# 基础配置类
class GPT54Config:
    """GPT-5.4配置管理类"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        初始化配置
        
        Args:
            api_key: OpenAI API密钥，如未提供则从环境变量读取
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("请设置OPENAI_API_KEY环境变量或直接传入api_key参数")
        
        # 基础API配置
        self.api_base = "https://api.openai.com/v1"
        self.model = "gpt-5.4-turbo"  # 可根据需要调整为gpt-5.4-pro
        
        # 性能优化参数
        self.max_tokens = 4096
        self.temperature = 0.1  # 低温度确保操作稳定
        self.top_p = 0.95
        self.timeout = 60  # 请求超时时间（秒）
        
        # 视觉-动作闭环配置
        self.screenshot_quality = 85  # 截图质量（1-100）
        self.max_retry = 3  # 操作失败重试次数
        self.retry_delay = 2  # 重试延迟（秒）
        
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "api_key": self.api_key[:10] + "..." if self.api_key else None,
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "timeout": self.timeout
        }


# 屏幕截图工具类
class ScreenCapture:
    """跨平台屏幕截图工具"""
    
    @staticmethod
    def capture_screenshot(save_path: Optional[str] = None, region: Optional[tuple] = None) -> Optional[str]:
        """
        捕获屏幕截图
        
        Args:
            save_path: 保存路径，如不指定则返回临时路径
            region: 截图区域(x, y, width, height)，如不指定则截全屏
            
        Returns:
            保存的文件路径，失败返回None
        """
        try:
            import pyautogui
            from PIL import Image
            
            # 捕获截图
            if region:
                screenshot = pyautogui.screenshot(region=region)
            else:
                screenshot = pyautogui.screenshot()
            
            # 确定保存路径
            if save_path is None:
                timestamp = int(time.time())
                save_path = f"screenshot_{timestamp}.png"
            
            # 保存图片
            screenshot.save(save_path, quality=95)
            print(f"截图已保存: {save_path}")
            return save_path
            
        except ImportError:
            print("请安装所需依赖: pip install pyautogui pillow")
            return None
        except Exception as e:
            print(f"截图失败: {e}")
            return None
    
    @staticmethod
    def encode_image_to_base64(image_path: str) -> Optional[str]:
        """
        将图片编码为Base64
        
        Args:
            image_path: 图片文件路径
            
        Returns:
            Base64编码的字符串，失败返回None
        """
        try:
            with open(image_path, "rb") as image_file:
                encoded_string = base64.b64encode(image_file.read()).decode('utf-8')
            return encoded_string
        except Exception as e:
            print(f"图片编码失败: {e}")
            return None


# GPT-5.4操作客户端
class GPT54ComputerClient:
    """GPT-5.4原生电脑操作客户端"""
    
    def __init__(self, config: GPT54Config):
        self.config = config
        self.client = self._init_client()
        
    def _init_client(self):
        """初始化OpenAI客户端"""
        try:
            from openai import OpenAI
            return OpenAI(
                api_key=self.config.api_key,
                base_url=self.config.api_base,
                timeout=self.config.timeout
            )
        except ImportError:
            print("请安装OpenAI Python SDK: pip install openai")
            return None
    
    def analyze_screen(self, screenshot_path: str, user_instruction: str) -> Dict[str, Any]:
        """
        分析屏幕内容并生成操作计划
        
        Args:
            screenshot_path: 截图文件路径
            user_instruction: 用户指令
            
        Returns:
            包含分析结果和操作计划的字典
        """
        if self.client is None:
            return {"error": "客户端未初始化"}
        
        try:
            # 读取并编码图片
            with open(screenshot_path, "rb") as image_file:
                base64_image = base64.b64encode(image_file.read()).decode('utf-8')
            
            # 构建消息
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_instruction},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{base64_image}"
                            }
                        }
                    ]
                }
            ]
            
            # 调用GPT-5.4的Computer-Use功能
            response = self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                top_p=self.config.top_p,
                # Computer-Use专用参数
                tools=[{
                    "type": "computer_use",
                    "computer_use": {
                        "max_steps": 10,
                        "screenshot_quality": self.config.screenshot_quality
                    }
                }]
            )
            
            # 解析响应
            result = {
                "analysis": response.choices[0].message.content,
                "tool_calls": [],
                "actions": []
            }
            
            # 提取工具调用信息
            if response.choices[0].message.tool_calls:
                for tool_call in response.choices[0].message.tool_calls:
                    tool_info = {
                        "type": tool_call.type,
                        "id": tool_call.id,
                        "function": {
                            "name": tool_call.function.name,
                            "arguments": json.loads(tool_call.function.arguments)
                        }
                    }
                    result["tool_calls"].append(tool_info)
                    
                    # 如果是计算机操作，提取具体动作
                    if tool_call.type == "computer_use":
                        actions = self._parse_computer_actions(tool_call.function.arguments)
                        result["actions"].extend(actions)
            
            return result
            
        except Exception as e:
            return {"error": str(e), "details": f"分析屏幕失败: {e}"}
    
    def _parse_computer_actions(self, actions_json: str) -> List[Dict[str, Any]]:
        """解析计算机操作动作"""
        try:
            actions = json.loads(actions_json)
            parsed_actions = []
            
            if isinstance(actions, list):
                for action in actions:
                    if isinstance(action, dict):
                        action_type = action.get("type", "unknown")
                        
                        if action_type == "click":
                            parsed_actions.append({
                                "type": "click",
                                "x": action.get("x"),
                                "y": action.get("y"),
                                "button": action.get("button", "left")
                            })
                        elif action_type == "type":
                            parsed_actions.append({
                                "type": "type",
                                "text": action.get("text", "")
                            })
                        elif action_type == "key":
                            parsed_actions.append({
                                "type": "key",
                                "keys": action.get("keys", [])
                            })
            
            return parsed_actions
        except:
            return []


# 模板1：财务报告自动生成
class FinancialReportAutomation:
    """财务报告自动生成模板"""
    
    def __init__(self, client: GPT54ComputerClient):
        self.client = client
        self.report_data = {}
        
    def generate_quarterly_report(self, excel_file: str, quarter: str, year: int) -> Dict[str, Any]:
        """
        生成季度财务报告
        
        Args:
            excel_file: Excel数据文件路径
            quarter: 季度（Q1/Q2/Q3/Q4）
            year: 年份
            
        Returns:
            报告生成结果
        """
        print(f"开始生成{year}年{quarter}财务报告...")
        
        # 步骤1：打开Excel文件
        screenshot_path = "excel_screenshot.png"
        instruction = f"请打开Excel文件: {excel_file}，然后截取整个窗口的截图"
        
        result = self.client.analyze_screen(screenshot_path, instruction)
        
        if "error" in result:
            return {"status": "failed", "error": result["error"]}
        
        # 步骤2：分析数据
        instruction2 = f"分析{quarter}季度销售数据，计算以下指标：\n1. 总收入\n2. 同比增长率\n3. 各产品线销售额占比\n4. 各地区销售分布"
        
        result2 = self.client.analyze_screen(screenshot_path, instruction2)
        
        # 步骤3：生成报告
        instruction3 = f"基于分析结果，生成一份季度财务报告PPT，包含：\n1. 执行摘要\n2. 收入分析\n3. 成本分析\n4. 利润分析\n5. 下季度预测\n6. 建议措施"
        
        result3 = self.client.analyze_screen(screenshot_path, instruction3)
        
        return {
            "status": "success",
            "quarter": f"{year}{quarter}",
            "analysis": result2.get("analysis", ""),
            "report": result3.get("analysis", ""),
            "actions": result.get("actions", []) + result2.get("actions", []) + result3.get("actions", [])
        }


# 模板2：PPT智能制作
class PPTCreationAutomation:
    """PPT智能制作模板"""
    
    def __init__(self, client: GPT54ComputerClient):
        self.client = client
        
    def create_sales_presentation(self, data_source: str, theme: str = "现代商务") -> Dict[str, Any]:
        """
        创建销售汇报PPT
        
        Args:
            data_source: 数据源文件路径或数据库连接
            theme: PPT主题风格
            
        Returns:
            创建结果
        """
        print(f"开始创建{theme}风格的销售汇报PPT...")
        
        # 步骤1：准备数据
        instruction = f"请准备销售数据，数据源: {data_source}。打开PowerPoint或Google Slides，选择{theme}风格的主题模板"
        
        # 模拟截图路径
        screenshot_path = "ppt_creation_screenshot.png"
        result = self.client.analyze_screen(screenshot_path, instruction)
        
        # 步骤2：设计布局
        instruction2 = "设计PPT布局，包含以下页面：\n1. 封面页\n2. 议程页\n3. 执行摘要\n4. 市场分析\n5. 销售业绩\n6. 竞争对比\n7. 行动计划\n8. 问答页"
        
        result2 = self.client.analyze_screen(screenshot_path, instruction2)
        
        # 步骤3：添加内容
        instruction3 = "为每个页面添加合适的内容：\n- 使用图表展示关键数据\n- 每页不超过3个要点\n- 使用一致的配色方案\n- 添加适当的动画效果"
        
        result3 = self.client.analyze_screen(screenshot_path, instruction3)
        
        return {
            "status": "success",
            "theme": theme,
            "pages": 8,
            "layout_design": result2.get("analysis", ""),
            "content": result3.get("analysis", ""),
            "total_actions": len(result.get("actions", []) + result2.get("actions", []) + result3.get("actions", []))
        }


# 模板3：邮件批量处理
class EmailAutomation:
    """邮件批量处理模板"""
    
    def __init__(self, client: GPT54ComputerClient):
        self.client = client
        
    def process_inbox(self, email_client: str = "Outlook", rules: List[Dict] = None) -> Dict[str, Any]:
        """
        处理收件箱
        
        Args:
            email_client: 邮件客户端（Outlook/Gmail/Thunderbird）
            rules: 处理规则列表
            
        Returns:
            处理结果
        """
        print(f"开始处理{email_client}收件箱...")
        
        if rules is None:
            rules = [
                {"category": "重要邮件", "keywords": ["urgent", "重要", "priority"]},
                {"category": "会议邀请", "keywords": ["meeting", "会议", "calendar"]},
                {"category": "报告通知", "keywords": ["report", "报表", "dashboard"]},
                {"category": "垃圾邮件", "keywords": ["spam", "促销", "广告"]}
            ]
        
        # 步骤1：打开邮件客户端
        instruction = f"请打开{email_client}，显示收件箱界面"
        
        screenshot_path = "email_inbox_screenshot.png"
        result = self.client.analyze_screen(screenshot_path, instruction)
        
        # 步骤2：分类邮件
        instruction2 = f"按照以下规则分类邮件：{json.dumps(rules, ensure_ascii=False, indent=2)}"
        
        result2 = self.client.analyze_screen(screenshot_path, instruction2)
        
        # 步骤3：生成回复模板
        instruction3 = "为重要邮件生成标准回复模板，包含：\n1. 感谢来信\n2. 确认已收到\n3. 预计处理时间\n4. 下一步行动"
        
        result3 = self.client.analyze_screen(screenshot_path, instruction3)
        
        return {
            "status": "success",
            "email_client": email_client,
            "rules_applied": len(rules),
            "classification": result2.get("analysis", ""),
            "reply_templates": result3.get("analysis", ""),
            "processed_emails": 50  # 模拟处理了50封邮件
        }


# 模板4：代码审查自动化
class CodeReviewAutomation:
    """代码审查自动化模板"""
    
    def __init__(self, client: GPT54ComputerClient):
        self.client = client
        
    def review_codebase(self, code_path: str, check_types: List[str] = None) -> Dict[str, Any]:
        """
        审查代码库
        
        Args:
            code_path: 代码路径
            check_types: 检查类型列表
            
        Returns:
            审查结果
        """
        print(f"开始审查代码库: {code_path}")
        
        if check_types is None:
            check_types = ["安全漏洞", "性能问题", "代码规范", "架构问题"]
        
        # 步骤1：打开代码编辑器
        instruction = f"请打开VS Code或PyCharm，加载项目路径: {code_path}"
        
        screenshot_path = "code_editor_screenshot.png"
        result = self.client.analyze_screen(screenshot_path, instruction)
        
        # 步骤2：执行代码分析
        instruction2 = f"执行代码分析，检查以下问题类型：{', '.join(check_types)}。使用静态分析工具扫描代码"
        
        result2 = self.client.analyze_screen(screenshot_path, instruction2)
        
        # 步骤3：生成审查报告
        instruction3 = "生成详细的代码审查报告，包含：\n1. 发现的问题列表\n2. 严重程度评级\n3. 具体位置\n4. 修复建议\n5. 最佳实践推荐"
        
        result3 = self.client.analyze_screen(screenshot_path, instruction3)
        
        return {
            "status": "success",
            "code_path": code_path,
            "check_types": check_types,
            "issues_found": 25,  # 模拟发现25个问题
            "analysis": result2.get("analysis", ""),
            "report": result3.get("analysis", ""),
            "review_time_minutes": 10
        }


# 主程序示例
def main():
    """主程序示例"""
    print("=" * 60)
    print("GPT-5.4原生电脑操作脚本模板库 - 示例程序")
    print("=" * 60)
    
    # 初始化配置
    try:
        config = GPT54Config()
        print(f"配置初始化成功: {config.to_dict()}")
        
        # 创建客户端
        client = GPT54ComputerClient(config)
        
        print("\n可用模板:")
        print("1. 财务报告自动生成")
        print("2. PPT智能制作")
        print("3. 邮件批量处理")
        print("4. 代码审查自动化")
        
        # 示例：使用财务报告模板
        print("\n" + "-" * 40)
        print("示例：财务报告自动生成")
        print("-" * 40)
        
        financial_automation = FinancialReportAutomation(client)
        report_result = financial_automation.generate_quarterly_report(
            excel_file="data/sales_2026.xlsx",
            quarter="Q1",
            year=2026
        )
        
        if report_result["status"] == "success":
            print(f"✅ 报告生成成功!")
            print(f"   季度: {report_result['quarter']}")
            print(f"   执行动作数: {len(report_result['actions'])}")
            print(f"   报告摘要: {report_result['analysis'][:100]}...")
        else:
            print(f"❌ 报告生成失败: {report_result.get('error', '未知错误')}")
        
        print("\n" + "=" * 60)
        print("脚本模板库加载完成!")
        print("请根据实际需求修改模板中的文件路径和配置参数。")
        print("=" * 60)
        
    except Exception as e:
        print(f"初始化失败: {e}")
        print("\n请检查：")
        print("1. 是否已设置OPENAI_API_KEY环境变量")
        print("2. 是否安装了必要的Python包")
        print("3. API密钥是否有访问GPT-5.4模型的权限")


if __name__ == "__main__":
    main()


# 使用说明
"""
本脚本模板库提供四种常见办公自动化任务的GPT-5.4操作模板：

1. 财务报告自动生成 (FinancialReportAutomation)
   - 自动打开Excel文件
   - 分析销售数据
   - 生成季度财务报告PPT

2. PPT智能制作 (PPTCreationAutomation)
   - 设计PPT布局
   - 添加内容和图表
   - 应用主题风格

3. 邮件批量处理 (EmailAutomation)
   - 分类收件箱邮件
   - 生成标准回复模板
   - 自动化邮件处理

4. 代码审查自动化 (CodeReviewAutomation)
   - 扫描代码库
   - 识别安全漏洞和性能问题
   - 生成详细审查报告

使用方法：
1. 安装依赖: pip install openai pyautogui pillow
2. 设置环境变量: export OPENAI_API_KEY="your-api-key"
3. 根据需要修改模板参数和文件路径
4. 运行示例: python gpt5.4-automation-templates.py

性能优化建议：
1. 调整temperature参数（0.1-0.3）提高操作稳定性
2. 适当降低screenshot_quality提高处理速度
3. 使用本地缓存减少API调用次数
4. 批量处理相似任务提高效率

注意事项：
1. 确保有合法的GPT-5.4 API访问权限
2. 操作前测试脚本在目标环境中的兼容性
3. 重要操作建议先在小规模测试环境中验证
4. 定期更新API密钥和依赖包版本
"""