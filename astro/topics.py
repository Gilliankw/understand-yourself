"""Topic (life domain) definitions for user selection.

Each topic maps to one primary house.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TopicDefinition:
    key: str
    label: str       # 用户界面显示名称
    house: int       # 主要宫位
    description: str


TOPIC_REGISTRY: dict[str, TopicDefinition] = {
    "love": TopicDefinition(
        key="love",
        label="恋爱",
        house=5,
        description="爱情吸引力、恋爱模式、浪漫关系",
    ),
    "marriage": TopicDefinition(
        key="marriage",
        label="婚姻",
        house=7,
        description="伴侣特质、婚姻关系模式、长期承诺",
    ),
    "work": TopicDefinition(
        key="work",
        label="工作",
        house=6,
        description="日常工作环境、工作方式、工作压力",
    ),
    "career": TopicDefinition(
        key="career",
        label="事业",
        house=10,
        description="社会地位、事业发展、名望与成就",
    ),
    "wealth": TopicDefinition(
        key="wealth",
        label="财富",
        house=2,
        description="财务状况、赚钱模式、价值观与物质",
    ),
    "study": TopicDefinition(
        key="study",
        label="学习",
        house=3,
        description="学习能力、沟通方式、信息处理",
    ),
    "family": TopicDefinition(
        key="family",
        label="家庭",
        house=4,
        description="原生家庭、家庭模式、内在安全感",
    ),
    "social": TopicDefinition(
        key="social",
        label="社交",
        house=11,
        description="社交圈层、友谊、群体归属感",
    ),
    "transformation": TopicDefinition(
        key="transformation",
        label="兴趣特长",
        house=8,
        description="兴趣方向、天赋优势、容易投入且更易做好的领域",
    ),
    "health": TopicDefinition(
        key="health",
        label="健康",
        house=6,
        description="身体健康状况、慢性问题、生活习惯",
    ),
}


def get_topic(key: str) -> TopicDefinition | None:
    return TOPIC_REGISTRY.get(key)


def get_all_topics() -> list[TopicDefinition]:
    return list(TOPIC_REGISTRY.values())
