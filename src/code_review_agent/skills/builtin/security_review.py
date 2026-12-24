"""安全审查 skill。"""

from __future__ import annotations

from code_review_agent.core.models import FindingCategory
from code_review_agent.skills.base import AgentReviewSkill, build_skill_prompt

_SYSTEM_PROMPT = build_skill_prompt(
    skill_name="security_review",
    role="一名安全审查专家",
    focus_areas=[
        "SQL 注入：是否用字符串拼接构造 SQL，应使用参数化查询",
        "命令注入：subprocess 是否用 shell=True 拼接用户输入",
        "XSS：输出到前端是否对用户输入转义",
        "路径遍历：文件路径是否校验，防止 ../ 逃逸",
        "敏感信息：是否硬编码密钥/密码/Token，日志是否泄露敏感字段",
        "不安全的反序列化：是否对不可信数据 pickle.load / yaml.load",
        "弱加密与弱随机：密码哈希是否用 MD5/SHA1，安全随机是否用了 random",
    ],
)


class SecurityReviewSkill(AgentReviewSkill):
    name = "security_review"
    category = FindingCategory.SECURITY
    description = "安全审查：注入、XSS、敏感信息、弱加密、反序列化"
    system_prompt = _SYSTEM_PROMPT
