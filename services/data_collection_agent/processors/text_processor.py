"""文本数据处理器 - 处理症状描述、用药记录等自由文本"""
import json
import re
from shared.llm.client import chat_completion


async def extract_health_indicators(text: str) -> dict:
    """从自由文本中提取健康指标"""
    prompt = f"""从以下患者描述中提取健康相关指标，返回 JSON：
- symptoms: 症状列表
- medications_mentioned: 提到的药物
- vital_signs: 生命体征（如有数值）
- duration: 持续时间
- severity: 严重程度 (mild/moderate/severe/unknown)

患者描述：{text}

只返回 JSON，不要其他内容。"""
    result = await chat_completion("你是医疗数据提取专家。只返回JSON。", prompt, temperature=0.1)
    try:
        return json.loads(result)
    except json.JSONDecodeError:
        return {"symptoms": [], "medications_mentioned": [], "vital_signs": {}, "duration": "", "severity": "unknown", "raw_text": text}


def parse_vital_sign(text: str) -> dict:
    """正则提取生命体征数值"""
    vitals = {}
    bp_match = re.search(r"血压[：:]\s*(\d+)/(\d+)", text)
    if bp_match:
        vitals["blood_pressure"] = f"{bp_match.group(1)}/{bp_match.group(2)}"

    hr_match = re.search(r"心率[：:]\s*(\d+)", text)
    if hr_match:
        vitals["heart_rate"] = int(hr_match.group(1))

    sugar_match = re.search(r"血糖[：:]\s*(\d+\.?\d*)", text)
    if sugar_match:
        vitals["blood_sugar"] = float(sugar_match.group(1))

    weight_match = re.search(r"体重[：:]\s*(\d+\.?\d*)", text)
    if weight_match:
        vitals["weight"] = float(weight_match.group(1))

    temp_match = re.search(r"体温[：:]\s*(\d+\.?\d*)", text)
    if temp_match:
        vitals["temperature"] = float(temp_match.group(1))

    return vitals
