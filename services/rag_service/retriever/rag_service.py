"""RAG 服务 - 医疗知识检索增强生成

提供：
- 医疗文档向量化与存储
- 语义检索
- 知识增强 Prompt 构建
"""
import json
import hashlib
from typing import Any
import chromadb
from chromadb.config import Settings as ChromaSettings
from shared.llm.client import get_embedding, chat_completion
from shared.llm.prompts import RAG_QA_SYSTEM
from shared.config import settings
from shared.utils.logger import logger


class MedicalRAGService:
    """医疗 RAG 服务"""

    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self.collection = self.client.get_or_create_collection(
            name="medical_knowledge",
            metadata={"description": "VDTS 医疗知识库"},
        )
        self._initialized = False

    async def initialize(self, documents: list[dict] | None = None):
        """初始化知识库 - 加载默认医疗知识文档"""
        if self._initialized:
            return

        # 默认医疗知识文档
        default_docs = documents or [
            {
                "title": "高血压用药指南",
                "content": "高血压患者应低盐低脂饮食，每日盐摄入量不超过6g。常用降压药包括：ACEI类（普利类）、ARB类（沙坦类）、CCB类（地平类）、利尿剂、β受体阻滞剂。服药期间需定期监测血压，避免突然停药。",
                "category": "用药指南",
            },
            {
                "title": "糖尿病管理要点",
                "content": "2型糖尿病患者应控制碳水化合物摄入，定期监测空腹及餐后血糖。常用药物：二甲双胍（一线用药）、磺脲类、DPP-4抑制剂、SGLT-2抑制剂、GLP-1受体激动剂、胰岛素。HbA1c目标<7%。",
                "category": "疾病管理",
            },
            {
                "title": "药物相互作用注意事项",
                "content": "阿司匹林与布洛芬联用增加胃肠道出血风险。华法林与多种药物存在相互作用，需监测INR值。头孢类抗生素与酒精可产生双硫仑样反应。他汀类药物与葡萄柚同服可增加肌肉损伤风险。",
                "category": "用药安全",
            },
            {
                "title": "高血脂治疗原则",
                "content": "血脂异常首选生活方式干预（饮食控制+运动）。常用降脂药：他汀类（阿托伐他汀、瑞舒伐他汀）、贝特类、依折麦布、PCSK9抑制剂。服用他汀类需定期监测肝功能和肌酸激酶。",
                "category": "用药指南",
            },
            {
                "title": "慢性病复查建议",
                "content": "高血压患者每3-6个月复查血压、电解质、肾功能。糖尿病患者每3个月查HbA1c，每年查眼底、尿微量白蛋白、神经病变。高血脂患者每3-6个月查血脂、肝功能。冠心病患者每年查心电图、心脏超声。",
                "category": "复查指导",
            },
            {
                "title": "合理用药基本原则",
                "content": "1. 遵医嘱用药，不自行增减剂量或停药。2. 了解药物不良反应，出现异常及时就医。3. 注意药物相互作用，就诊时告知医生正在服用的所有药物。4. 特殊人群（孕妇、儿童、老年人、肝肾功异常者）用药需特别谨慎。5. 过期药品不可使用。",
                "category": "用药安全",
            },
            {
                "title": "生活方式干预处方",
                "content": "健康生活方式建议：每周至少150分钟中等强度有氧运动（快走、游泳、骑行）；限制饮酒（男性<25g/天，女性<15g/天）；戒烟；保证7-8小时睡眠；BMI控制在18.5-24；腰围男性<90cm，女性<85cm。",
                "category": "健康管理",
            },
        ]

        # 向量化并存入 ChromaDB
        for i, doc in enumerate(default_docs):
            doc_id = hashlib.md5(doc["title"].encode()).hexdigest()[:16]
            try:
                # 检查是否已存在
                existing = self.collection.get(ids=[doc_id])
                if existing and existing["ids"]:
                    continue

                embedding = await get_embedding(doc["content"])
                self.collection.add(
                    ids=[doc_id],
                    embeddings=[embedding],
                    metadatas=[{"title": doc["title"], "category": doc.get("category", ""), "source": "vdts_default"}],
                    documents=[doc["content"]],
                )
                logger.info(f"RAG 初始化: 已索引文档 '{doc['title']}'")
            except Exception as e:
                logger.warning(f"RAG 初始化文档 '{doc['title']}' 失败: {e}")

        self._initialized = True
        logger.info(f"RAG 服务初始化完成，共 {self.collection.count()} 篇文档")

    async def search(self, query: str, n_results: int = 3) -> list[dict]:
        """向量检索"""
        if not self._initialized:
            await self.initialize()

        try:
            query_embedding = await get_embedding(query)
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                include=["documents", "metadatas", "distances"],
            )
            docs = []
            if results["documents"] and results["documents"][0]:
                for i, doc in enumerate(results["documents"][0]):
                    docs.append({
                        "content": doc,
                        "title": results["metadatas"][0][i].get("title", ""),
                        "category": results["metadatas"][0][i].get("category", ""),
                        "score": 1 - results["distances"][0][i],  # 距离转为相似度
                    })
            return docs
        except Exception as e:
            logger.error(f"RAG 检索失败: {e}")
            return []

    async def ask(self, question: str, context_docs: list[dict] | None = None) -> dict:
        """基于 RAG 的问答"""
        if context_docs is None:
            context_docs = await self.search(question)

        context_text = "\n---\n".join([
            f"[{doc['title']}] {doc['content']}"
            for doc in context_docs
        ])

        prompt = RAG_QA_SYSTEM.format(context=context_text, question=question)
        answer = await chat_completion(
            system_prompt="你是基于医疗知识库的专业问答系统。严格基于参考资料回答。",
            user_message=prompt,
            temperature=0.2,
        )

        return {
            "question": question,
            "answer": answer,
            "sources": [{"title": d["title"], "score": round(d["score"], 3)} for d in context_docs],
        }


rag_service = MedicalRAGService()
