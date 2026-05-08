"""医疗知识图谱服务

基于 NetworkX 构建轻量级医疗知识图谱：
节点类型：药品、疾病、症状、检查、推荐方案
关系类型：治疗、禁忌、不良反应、适用人群、需要检查
"""
import json
from typing import Any
import networkx as nx
from shared.utils.logger import logger


class MedicalKnowledgeGraph:
    """医疗知识图谱"""

    def __init__(self):
        self.graph = nx.MultiDiGraph()
        self._initialized = False

    def initialize(self):
        """初始化医疗知识图谱 - 构建基础医学本体"""
        if self._initialized:
            return

        # ---- 药品节点 ----
        drugs = [
            {"id": "drug_aspirin", "name": "阿司匹林", "category": "NSAID/抗血小板", "type": "drug"},
            {"id": "drug_ibuprofen", "name": "布洛芬", "category": "NSAID", "type": "drug"},
            {"id": "drug_metformin", "name": "二甲双胍", "category": "双胍类降糖药", "type": "drug"},
            {"id": "drug_atorvastatin", "name": "阿托伐他汀", "category": "他汀类降脂药", "type": "drug"},
            {"id": "drug_amlodipine", "name": "氨氯地平", "category": "CCB类降压药", "type": "drug"},
            {"id": "drug_lisinopril", "name": "赖诺普利", "category": "ACEI类降压药", "type": "drug"},
            {"id": "drug_warfarin", "name": "华法林", "category": "抗凝药", "type": "drug"},
            {"id": "drug_insulin", "name": "胰岛素", "category": "降糖药/激素", "type": "drug"},
            {"id": "drug_cephalosporin", "name": "头孢类抗生素", "category": "抗生素", "type": "drug"},
        ]

        # ---- 疾病节点 ----
        diseases = [
            {"id": "dis_hypertension", "name": "高血压", "category": "心血管疾病", "type": "disease"},
            {"id": "dis_diabetes_t2", "name": "2型糖尿病", "category": "内分泌代谢疾病", "type": "disease"},
            {"id": "dis_hyperlipidemia", "name": "高脂血症", "category": "代谢疾病", "type": "disease"},
            {"id": "dis_chd", "name": "冠心病", "category": "心血管疾病", "type": "disease"},
            {"id": "dis_gastric_ulcer", "name": "胃溃疡", "category": "消化系统疾病", "type": "disease"},
            {"id": "dis_asthma", "name": "哮喘", "category": "呼吸系统疾病", "type": "disease"},
            {"id": "dis_renal_insufficiency", "name": "肾功能不全", "category": "泌尿系统疾病", "type": "disease"},
            {"id": "dis_hyperuricemia", "name": "高尿酸血症", "category": "代谢疾病", "type": "disease"},
        ]

        # ---- 症状节点 ----
        symptoms = [
            {"id": "sym_headache", "name": "头痛", "type": "symptom"},
            {"id": "sym_dizziness", "name": "头晕", "type": "symptom"},
            {"id": "sym_chest_pain", "name": "胸痛", "type": "symptom"},
            {"id": "sym_palpitation", "name": "心悸", "type": "symptom"},
            {"id": "sym_fatigue", "name": "乏力", "type": "symptom"},
            {"id": "sym_nausea", "name": "恶心", "type": "symptom"},
            {"id": "sym_edema", "name": "水肿", "type": "symptom"},
            {"id": "sym_blurred_vision", "name": "视力模糊", "type": "symptom"},
        ]

        # ---- 检查节点 ----
        exams = [
            {"id": "exam_bp", "name": "血压测量", "type": "examination"},
            {"id": "exam_blood_sugar", "name": "血糖检测", "type": "examination"},
            {"id": "exam_hba1c", "name": "糖化血红蛋白", "type": "examination"},
            {"id": "exam_lipid", "name": "血脂四项", "type": "examination"},
            {"id": "exam_ecg", "name": "心电图", "type": "examination"},
            {"id": "exam_liver_function", "name": "肝功能", "type": "examination"},
            {"id": "exam_renal_function", "name": "肾功能", "type": "examination"},
            {"id": "exam_fundus", "name": "眼底检查", "type": "examination"},
        ]

        # 添加所有节点
        for node in drugs + diseases + symptoms + exams:
            self.graph.add_node(node["id"], **node)

        # ---- 关系：治疗 ----
        treatments = [
            ("drug_amlodipine", "dis_hypertension", "治疗"),
            ("drug_lisinopril", "dis_hypertension", "治疗"),
            ("drug_metformin", "dis_diabetes_t2", "治疗（一线）"),
            ("drug_insulin", "dis_diabetes_t2", "治疗"),
            ("drug_atorvastatin", "dis_hyperlipidemia", "治疗"),
            ("drug_aspirin", "dis_chd", "预防血栓"),
            ("drug_warfarin", "dis_chd", "抗凝治疗"),
        ]
        for src, dst, rel_type in treatments:
            self.graph.add_edge(src, dst, relation=rel_type)

        # ---- 关系：禁忌 ----
        contraindications = [
            ("drug_aspirin", "dis_gastric_ulcer", "禁忌"),
            ("drug_ibuprofen", "dis_renal_insufficiency", "禁忌"),
            ("drug_ibuprofen", "dis_gastric_ulcer", "禁忌"),
            ("drug_metformin", "dis_renal_insufficiency", "慎用"),
        ]
        for src, dst, rel_type in contraindications:
            self.graph.add_edge(src, dst, relation=rel_type, category="contraindication")

        # ---- 关系：疾病需检查 ----
        disease_exams = [
            ("dis_hypertension", "exam_bp", "常规监测"),
            ("dis_diabetes_t2", "exam_blood_sugar", "常规监测"),
            ("dis_diabetes_t2", "exam_hba1c", "每3个月"),
            ("dis_diabetes_t2", "exam_fundus", "每年"),
            ("dis_hyperlipidemia", "exam_lipid", "每3-6个月"),
            ("dis_chd", "exam_ecg", "每年"),
            ("dis_hypertension", "exam_renal_function", "每6个月"),
            ("dis_hyperuricemia", "exam_renal_function", "每6个月"),
        ]
        for src, dst, freq in disease_exams:
            self.graph.add_edge(src, dst, relation="需要检查", frequency=freq)

        # ---- 关系：药物相互作用 ----
        interactions = [
            ("drug_aspirin", "drug_ibuprofen", "增加出血风险"),
            ("drug_aspirin", "drug_warfarin", "严重出血风险"),
            ("drug_cephalosporin", "drug_metformin", "注意监测（理论风险）"),
        ]
        for src, dst, desc in interactions:
            self.graph.add_edge(src, dst, relation="相互作用", description=desc)

        self._initialized = True
        logger.info(f"知识图谱初始化完成: {self.graph.number_of_nodes()} 节点, {self.graph.number_of_edges()} 边")

    def query_drug_info(self, drug_name: str) -> dict:
        """查询药品相关信息"""
        if not self._initialized:
            self.initialize()

        node_id = None
        for nid, data in self.graph.nodes(data=True):
            if data.get("name") == drug_name and data.get("type") == "drug":
                node_id = nid
                break

        if not node_id:
            return {"found": False, "message": f"未找到药品 '{drug_name}'"}

        # 获取治疗的疾病
        treats = []
        for _, target, data in self.graph.out_edges(node_id, data=True):
            target_data = self.graph.nodes.get(target, {})
            if target_data.get("type") == "disease":
                treats.append({"disease": target_data.get("name"), "relation": data.get("relation")})

        # 获取禁忌
        contraindications = []
        for _, target, data in self.graph.out_edges(node_id, data=True):
            if data.get("category") == "contraindication":
                target_data = self.graph.nodes.get(target, {})
                contraindications.append({"condition": target_data.get("name"), "level": data.get("relation")})

        return {"found": True, "drug": drug_name, "treats": treats, "contraindications": contraindications}

    def query_disease_info(self, disease_name: str) -> dict:
        """查询疾病信息"""
        if not self._initialized:
            self.initialize()

        node_id = None
        for nid, data in self.graph.nodes(data=True):
            if data.get("name") == disease_name and data.get("type") == "disease":
                node_id = nid
                break

        if not node_id:
            return {"found": False}

        # 获取治疗药物
        treatments = []
        for pred, _, data in self.graph.in_edges(node_id, data=True):
            pred_data = self.graph.nodes.get(pred, {})
            if pred_data.get("type") == "drug":
                treatments.append({"drug": pred_data.get("name"), "relation": data.get("relation")})

        # 获取需要做的检查
        exams = []
        for _, target, data in self.graph.out_edges(node_id, data=True):
            target_data = self.graph.nodes.get(target, {})
            if target_data.get("type") == "examination":
                exams.append({"exam": target_data.get("name"), "frequency": data.get("frequency", "")})

        return {"found": True, "disease": disease_name, "treatments": treatments, "recommended_exams": exams}

    def check_interaction(self, drug_a: str, drug_b: str) -> dict:
        """检查两种药物的相互作用"""
        if not self._initialized:
            self.initialize()

        id_a, id_b = None, None
        for nid, data in self.graph.nodes(data=True):
            if data.get("name") == drug_a:
                id_a = nid
            if data.get("name") == drug_b:
                id_b = nid

        if not id_a or not id_b:
            return {"found": False, "message": "药物未在知识图谱中"}

        for u, v, data in self.graph.edges(data=True):
            if (u == id_a and v == id_b) or (u == id_b and v == id_a):
                if data.get("relation") == "相互作用":
                    return {"found": True, "drug_a": drug_a, "drug_b": drug_b, "interaction": data.get("description", ""), "severity": "需要关注"}

        return {"found": False, "message": "未发现已知相互作用"}

    def get_health_check_plan(self, diseases: list[str]) -> list[dict]:
        """根据疾病列表生成检查计划"""
        if not self._initialized:
            self.initialize()

        plan = []
        for disease_name in diseases:
            info = self.query_disease_info(disease_name)
            if info.get("found"):
                for exam in info.get("recommended_exams", []):
                    plan.append({"disease": disease_name, "exam": exam["exam"], "frequency": exam["frequency"]})
        return plan


kg = MedicalKnowledgeGraph()
