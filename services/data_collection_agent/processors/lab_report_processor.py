"""化验单处理器 - 结构化化验数据"""
import json
from shared.llm.client import chat_completion


async def parse_lab_report(report_text: str) -> dict:
    """解析化验单文本，提取指标和参考范围"""
    prompt = f"""解析以下化验单内容，提取所有检测指标。
对每个指标返回：指标名称、检测值、单位、参考范围、是否异常。

化验单内容：
{report_text}

返回 JSON 格式：
{{
  "indicators": [
    {{"name": "...", "value": "...", "unit": "...", "reference_range": "...", "abnormal": true/false, "direction": "high/low/normal"}}
  ],
  "summary": "整体评估"
}}
只返回 JSON。"""
    result = await chat_completion("你是化验单解析专家。只返回JSON。", prompt, temperature=0.1)
    try:
        parsed = json.loads(result)
        parsed["raw_text"] = report_text
        return parsed
    except json.JSONDecodeError:
        return {"indicators": [], "summary": "解析失败", "raw_text": report_text}


# 常见化验指标正常值参考
NORMAL_RANGES = {
    "白细胞计数": ("3.5", "9.5", "10^9/L"),
    "红细胞计数": ("4.3", "5.8", "10^12/L"),
    "血红蛋白": ("130", "175", "g/L"),
    "血小板计数": ("125", "350", "10^9/L"),
    "空腹血糖": ("3.9", "6.1", "mmol/L"),
    "总胆固醇": ("2.8", "5.2", "mmol/L"),
    "甘油三酯": ("0.56", "1.7", "mmol/L"),
    "谷丙转氨酶ALT": ("9", "50", "U/L"),
    "谷草转氨酶AST": ("15", "40", "U/L"),
    "肌酐": ("59", "104", "μmol/L"),
    "尿酸": ("208", "428", "μmol/L"),
}


def check_abnormal(name: str, value: float) -> dict:
    """检查指标是否异常"""
    if name in NORMAL_RANGES:
        low, high, unit = NORMAL_RANGES[name]
        try:
            if value < float(low):
                return {"abnormal": True, "direction": "low", "reference": f"{low}-{high} {unit}"}
            elif value > float(high):
                return {"abnormal": True, "direction": "high", "reference": f"{low}-{high} {unit}"}
        except (ValueError, TypeError):
            pass
    return {"abnormal": False, "direction": "normal", "reference": ""}
