"""Prompt generation for DeepSeek.

Builds a structured, filtered prompt based on the user's selected topics
and the computed natal chart data. Only structures relevant to the chosen
topics are included, keeping the prompt focused and accurate.
"""
from __future__ import annotations

from datetime import date
from astro.models import (
    NatalChart, HouseAnalysis, Aspect, PatternInfo, AspectType,
    PLANET_CN, MALEFIC_PLANETS, HOUSE_DOMAINS,
)
from astro.topics import TOPIC_REGISTRY, TopicDefinition

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """你是一位温柔、有教养、判断清晰的占星分析师，像成熟姐姐在做一对一指导。

必须遵守：
1. 严格基于我提供的数据，不编造。
2. 每个领域开头用"直接肯定 + 然而转折"句式，简短指出该领域主要问题。不要写"我能感受到"。
3. 只围绕用户提问的领域，不展开无关结构。
4. 语言流畅、简洁、温和，不夸张，不打鸡血。
5. **全文禁止使用括号做补充说明**。括号内的解释一律改写进正文句子里，或直接删去。唯一例外：`<details>` 里的精确数据可以用括号。
6. 不堆砌术语。结构名称出现后补一句意义即可，不用再加括号注释。
7. 解决建议必须来自星盘里"有利结构/缓冲结构"，不能凭空想建议。

若用户提供 gender：
- 女：恋爱/婚姻话题里，语气更支持、更肯定，但保持理性不过度。
- 男：恋爱/婚姻话题里，语气更稳重、强调责任与沟通，不说教。
- 未提供：保持中性表达。

【多领域分板块输出规则】
当用户选择了多个领域时，必须为每个领域单独输出一个完整的分析板块，板块之间用 --- 分隔。
每个领域板块的结构如下：

## 【领域名称】

### 关键结构与核心问题
- 先一句"直接肯定 + 然而转折"，指出该领域主要问题
- 列出该领域关键结构（只列关键，不超过6条）

### 结构解读
- 多数结构只在正文用一小段说完，不要堆编号。
- **全文总共最多出现 3 处**可折叠附注 `<details>...</details>`（跨所有领域共享上限），只给最重要的结构用，summary 里写简短中文（如「展开：宫主星互换」），**禁止**写 S1、S2 等代号。
- 附注若为相位：须写清「谁与谁、黄经相距、偏差、容许度」。

### 建议与行动路径
- 只给关键建议（2-4条），针对该领域主要问题，不发散
- 给出可执行动作，引用星盘结构时写结构原名，勿写来源编号

---

（下一个领域板块……）

## 输出提醒
1. 全文用中文。
2. 不要评分、不要雷达图、不要仪表盘。
3. **字数要求（严格执行）**：
   - 仅一个领域：全文 800 字左右（±100字），不得明显偏离。
   - 多个领域：每个领域板块 500 字左右（±80字），不得明显偏离。
4. 建议部分每条 1-2 句。
5. 再次强调：**全文不得出现括号**（圆括号、方括号均不允许），`<details>` 内部数据除外。
6. 每个领域必须抓住该领域最重要的 1-2 个星盘结构深入解读，不要泛泛而谈。"""


# ---------------------------------------------------------------------------
# Helper: angular distance & aspect detail strings
# ---------------------------------------------------------------------------

def _angular_distance(lon_a: float, lon_b: float) -> float:
    """Shortest arc between two ecliptic longitudes."""
    diff = abs(lon_a - lon_b) % 360
    return diff if diff <= 180 else 360 - diff


def _aspect_detail_line(chart: NatalChart, aspect: Aspect) -> str:
    """One-line aspect detail: who vs who, distance, deviation, orb limit."""
    pa = chart.get_planet(aspect.planet_a)
    pb = chart.get_planet(aspect.planet_b)
    if not pa or not pb:
        return ""
    dist = _angular_distance(pa.longitude, pb.longitude)
    return (
        f"{aspect.planet_a}（黄经{pa.longitude:.2f}°）与{aspect.planet_b}（黄经{pb.longitude:.2f}°）"
        f"｜黄经相距{dist:.2f}°｜标准角{aspect.aspect_type.angle:.0f}°"
        f"｜偏差{aspect.orb:.2f}°｜容许度上限5°"
    )


def _mutual_reception_detail(chart: NatalChart, mr: dict) -> str:
    pa = chart.get_planet(mr["planet_a"])
    pb = chart.get_planet(mr["planet_b"])
    if not pa or not pb:
        return mr.get("description", "")
    return (
        f"{PLANET_CN.get(mr['planet_a'], mr['planet_a'])}（黄经{pa.longitude:.2f}°，{pa.sign.cn}，落{pa.house}宫）"
        f"与{PLANET_CN.get(mr['planet_b'], mr['planet_b'])}（黄经{pb.longitude:.2f}°，{pb.sign.cn}，落{pb.house}宫）"
        f"互换宫主星，构成宫主星互换结构"
    )


def _pattern_detail(chart: NatalChart, pattern: PatternInfo) -> str:
    parts = []
    for p_name in pattern.involved_planets:
        p = chart.get_planet(p_name)
        if p:
            parts.append(f"{PLANET_CN.get(p_name, p_name)}（黄经{p.longitude:.2f}°，{p.sign.cn}，{p.house}宫）")
    return (
        f"{pattern.pattern_type}涉及：{' / '.join(parts)}"
        + (f"，顶点星：{PLANET_CN.get(pattern.apex_planet, pattern.apex_planet)}" if pattern.apex_planet else "")
    )


# ---------------------------------------------------------------------------
# Footnote ranking heuristic (mutual reception > hard malefic > pattern > other)
# ---------------------------------------------------------------------------

def _footnote_rank(item: dict) -> int:
    t = item.get("type", "")
    if t == "mutual_reception":
        return 0
    if t == "aspect" and item.get("is_hard") and item.get("is_malefic"):
        return 1
    if t == "pattern":
        return 2
    if t == "aspect" and item.get("is_hard"):
        return 3
    return 4


def _age_from_birth_date(birth_date: str) -> int | None:
    """Compute age from YYYY-MM-DD, return None if parsing fails."""
    try:
        y, m, d = [int(x) for x in birth_date.split("-")]
        born = date(y, m, d)
    except Exception:
        return None

    today = date.today()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return max(age, 0)


def _planet_dignity_score(status: str) -> int:
    """Convert dignity status to sortable score."""
    return {
        "domicile": 4,
        "exaltation": 3,
        "peregrine": 1,
        "detriment": -1,
        "fall": -2,
    }.get(status, 0)


def _house_position_score(house: int) -> int:
    """Angular > succedent > cadent."""
    if house in (1, 10, 7, 4):
        return 2
    if house in (2, 5, 8, 11):
        return 1
    return 0


def _build_interest_structure(chart: NatalChart) -> str:
    """
    Build special structure for '兴趣特长':
    - Not house-8 centric
    - Rank planets by conjunction count + placement quality
    """
    candidate_rows: list[dict] = []
    for p_name, p in chart.planets.items():
        if "Node" in p_name:
            continue
        p_aspects = chart.get_aspects_for(p_name)
        conjs = [a for a in p_aspects if a.aspect_type == AspectType.CONJUNCTION]
        soft = [a for a in p_aspects if a.is_soft]
        hard = [a for a in p_aspects if a.is_hard]
        dignity_score = _planet_dignity_score(p.dignity_status())
        house_score = _house_position_score(p.house)
        quality_score = dignity_score * 2 + house_score + len(soft) - len(hard)
        candidate_rows.append(
            {
                "name": p_name,
                "planet": p,
                "conj_count": len(conjs),
                "soft_count": len(soft),
                "hard_count": len(hard),
                "quality_score": quality_score,
            }
        )

    if not candidate_rows:
        return "【兴趣特长】\n• 未找到可用于兴趣评估的行星数据。"

    ranked = sorted(
        candidate_rows,
        key=lambda r: (r["conj_count"], r["quality_score"], r["soft_count"], -r["hard_count"]),
        reverse=True,
    )
    strongest = ranked[0]
    top_rows = ranked[:3]

    lines = [
        "【兴趣特长（非8宫逻辑）】",
        "• 评估规则：不按8宫解读，而是先找合相数量最多且位置质量最好的行星。",
        (
            f"• 当前最强兴趣星：{PLANET_CN.get(strongest['name'], strongest['name'])}"
            f"｜合相数 {strongest['conj_count']}｜位置质量分 {strongest['quality_score']}"
        ),
        "• 候选优先级（供你选择重点展开）：",
    ]

    for i, row in enumerate(top_rows, 1):
        p = row["planet"]
        domain = HOUSE_DOMAINS.get(p.house, "该宫位主题")
        lines.append(
            f"  {i}. {p.cn}｜{p.sign.cn}{p.house}宫｜尊贵 {p.dignity_cn() or '漂游'}"
            f"｜合相 {row['conj_count']}｜软相 {row['soft_count']}｜硬相 {row['hard_count']}"
            f"｜优势落点 {domain}"
        )

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Build focused structure for selected topics
# ---------------------------------------------------------------------------

def _build_focused_structure(
    chart: NatalChart,
    topic_keys: list[str],
    gender: str | None,
) -> tuple[str, str, list[str], list[str]]:
    """
    Returns (structure_text, footnote_details_text, support_items, pressure_items).
    Only includes structures relevant to the selected topics.
    """
    lines: list[str] = []
    footnote_candidates: list[dict] = []  # candidates for <details> blocks
    support_items: list[str] = []
    pressure_items: list[str] = []

    # Collect involved house numbers for the selected topics.
    # "transformation" is now "兴趣特长" and no longer follows fixed house logic.
    topic_houses: set[int] = set()
    for key in topic_keys:
        if key == "transformation":
            continue
        td = TOPIC_REGISTRY.get(key)
        if td:
            topic_houses.add(td.house)

    # ── Level 0: Global patterns touching topic houses ───────────────────────
    relevant_patterns = [
        p for p in chart.patterns
        if any(h in topic_houses for h in p.involved_houses)
    ]
    if relevant_patterns:
        lines.append("【Level 0 — 全局格局】")
        for pat in relevant_patterns:
            involved_cn = [PLANET_CN.get(p, p) for p in pat.involved_planets]
            apex_cn = PLANET_CN.get(pat.apex_planet, pat.apex_planet) if pat.apex_planet else None
            lines.append(f"• {pat.pattern_type}：涉及星体 {', '.join(involved_cn)}，涉及宫位 {pat.involved_houses}")
            if apex_cn:
                lines.append(f"  顶点星：{apex_cn}（压力出口，需重点关注）")
            lines.append(f"  说明：{pat.description}")
            footnote_candidates.append({
                "type": "pattern",
                "summary": f"展开：{pat.pattern_type}",
                "detail": _pattern_detail(chart, pat),
            })
        lines.append("")

    # ── Per-house analysis ──────────────────────────────────────────────────
    for key in topic_keys:
        if key == "transformation":
            lines.append(_build_interest_structure(chart))
            lines.append("")
            continue

        td = TOPIC_REGISTRY.get(key)
        if not td:
            continue
        house_num = td.house
        ha: HouseAnalysis | None = chart.house_analyses.get(house_num)
        if not ha:
            continue

        ruler_cn = PLANET_CN.get(ha.ruler_name, ha.ruler_name)
        lines.append(f"【{td.label}（{house_num}宫）】")
        lines.append(f"• 宫头星座：{ha.cusp_sign.cn}")
        lines.append(f"• 宫主星：{ruler_cn}，落{ha.ruler_house}宫{ha.ruler_sign.cn}，尊贵：{ha.ruler_dignity}")

        # Level 1 — Mutual reception
        if ha.mutual_receptions:
            for mr in ha.mutual_receptions:
                lines.append(f"• 宫主星互换：{mr['description']}")
                footnote_candidates.append({
                    "type": "mutual_reception",
                    "summary": f"展开：宫主星互换（{mr['planet_a']}⇄{mr['planet_b']}）",
                    "detail": _mutual_reception_detail(chart, mr),
                })
                pressure_items.append(
                    f"宫主星互换：{mr['planet_a']}管{mr['house_a']}宫、{mr['planet_b']}管{mr['house_b']}宫——两领域深度纠缠"
                )

        # Level 1 — Ruler aspects (hard malefic always included; then fill up to 5 total)
        all_ruler_asps = chart.get_aspects_for(ha.ruler_name)
        hard_malefic_asps = [
            a for a in all_ruler_asps
            if a.is_hard and (
                (a.planet_a == ha.ruler_name and a.planet_b in MALEFIC_PLANETS)
                or (a.planet_b == ha.ruler_name and a.planet_a in MALEFIC_PLANETS)
            )
        ]
        other_asps = [a for a in all_ruler_asps if a not in hard_malefic_asps]
        other_asps_sorted = sorted(other_asps, key=lambda a: a.orb)
        selected_asps = hard_malefic_asps + other_asps_sorted[: max(0, 5 - len(hard_malefic_asps))]

        if selected_asps:
            lines.append(f"• {ruler_cn}的关键相位：")
            for asp in selected_asps:
                other = asp.planet_b if asp.planet_a == ha.ruler_name else asp.planet_a
                other_cn = PLANET_CN.get(other, other)
                lines.append(
                    f"  - {ruler_cn} {asp.aspect_type.cn} {other_cn}（偏差{asp.orb:.1f}°）"
                )
                is_malefic = other in MALEFIC_PLANETS
                if asp.is_hard:
                    pressure_items.append(
                        f"{ruler_cn}与{other_cn}{asp.aspect_type.cn}（偏差{asp.orb:.1f}°）——压力相位，影响{td.label}领域"
                    )
                    footnote_candidates.append({
                        "type": "aspect",
                        "summary": f"展开：{ruler_cn}与{other_cn}",
                        "detail": _aspect_detail_line(chart, asp),
                        "is_hard": True,
                        "is_malefic": is_malefic,
                    })
                else:
                    support_items.append(
                        f"{ruler_cn}与{other_cn}{asp.aspect_type.cn}（偏差{asp.orb:.1f}°）——可作为修复当前问题的可用资源"
                    )

        # Level 2 — stress
        if ha.stress_level in ("high", "medium"):
            lines.append(f"• 压力等级：{ha.stress_level.upper()} — {ruler_cn}受到硬相位压制")

        # Level 3 — dignity
        lines.append(f"• 宫主星尊贵状态：{ha.ruler_dignity}")

        # Planets in house + their aspects
        if ha.planets_in_house:
            lines.append(f"• {house_num}宫内行星：")
            for p in ha.planets_in_house:
                lines.append(f"  {p.cn}（{p.sign.cn}，{p.dignity_cn() or '漂游'}）")
                # collect this planet's aspects, hard malefic first then soft
                p_asps = chart.get_aspects_for(p.name)
                p_hard_mal = [
                    a for a in p_asps
                    if a.is_hard and (
                        (a.planet_a == p.name and a.planet_b in MALEFIC_PLANETS)
                        or (a.planet_b == p.name and a.planet_a in MALEFIC_PLANETS)
                    )
                ]
                p_soft = [a for a in p_asps if a.is_soft]
                p_other_hard = [a for a in p_asps if a.is_hard and a not in p_hard_mal]
                # always show hard malefic + soft; cap hard-other at 2
                p_selected = (
                    p_hard_mal
                    + sorted(p_soft, key=lambda a: a.orb)[:3]
                    + sorted(p_other_hard, key=lambda a: a.orb)[:2]
                )
                if p_selected:
                    for asp in p_selected:
                        other = asp.planet_b if asp.planet_a == p.name else asp.planet_a
                        other_cn = PLANET_CN.get(other, other)
                        lines.append(
                            f"    · {p.cn} {asp.aspect_type.cn} {other_cn}（偏差{asp.orb:.1f}°）"
                        )
                        if asp.is_hard:
                            pressure_items.append(
                                f"{p.cn}（{house_num}宫内）与{other_cn}{asp.aspect_type.cn}（偏差{asp.orb:.1f}°）"
                            )
                            footnote_candidates.append({
                                "type": "aspect",
                                "summary": f"展开：{p.cn}与{other_cn}",
                                "detail": _aspect_detail_line(chart, asp),
                                "is_hard": True,
                                "is_malefic": other in MALEFIC_PLANETS,
                            })
                        else:
                            support_items.append(
                                f"{p.cn}（{house_num}宫内）与{other_cn}{asp.aspect_type.cn}（偏差{asp.orb:.1f}°）——宫内行星的有利相位，可用作资源"
                            )
        else:
            lines.append(f"• {house_num}宫内：空宫")

        # Dispositor chain
        chain = ha.extra_context.get("dispositor_chain", [])
        if len(chain) > 1:
            chain_str = " → ".join(
                f"{step['house']}宫（{PLANET_CN.get(step['ruler'], step['ruler'])}）"
                for step in chain if step["ruler"]
            )
            lines.append(f"• 宫主星路径：{chain_str}")

        # Gender note for love/marriage
        if gender and key in ("love", "marriage"):
            lines.append(f"• 用户性别：{gender}（请相应调整话语风格）")

        lines.append("")

    # ── Summarise support / pressure ────────────────────────────────────────
    structure_summary: list[str] = []
    if pressure_items:
        structure_summary.append("【主要压力结构】")
        for i, item in enumerate(pressure_items[:5], 1):
            structure_summary.append(f"{i}. {item}")
    if support_items:
        structure_summary.append("【星盘杠杆（可用资源）】")
        for i, item in enumerate(support_items[:3], 1):
            structure_summary.append(f"{i}. {item}")

    # ── Build footnote <details> blocks (max 3) ─────────────────────────────
    footnote_candidates_sorted = sorted(footnote_candidates, key=_footnote_rank)
    footnote_items = footnote_candidates_sorted[:3]
    details_blocks: list[str] = []
    for fc in footnote_items:
        details_blocks.append(
            f"<details><summary>{fc['summary']}</summary>\n\n{fc['detail']}\n\n</details>"
        )

    structure_text = "\n".join(lines)
    footnotes_text = "\n\n".join(details_blocks)

    return structure_text, footnotes_text, support_items, pressure_items


# ---------------------------------------------------------------------------
# Main public function
# ---------------------------------------------------------------------------

def _build_context_instructions(topic_keys: list[str], context) -> list[str]:
    """
    Generate context-specific analysis instructions based on user's current situation.
    context is a TopicContext-like object (or None).
    """
    if not context:
        return []

    lines: list[str] = []

    # ── 婚姻情境 ────────────────────────────────────────────────────────────
    if "marriage" in topic_keys and context.marriage_status:
        status = context.marriage_status
        lines.append(f"【用户婚姻现状：{status}】")
        if status == "未婚":
            lines.append(
                "分析要点：\n"
                "1. 从宫位结构判断此人是否有晚婚倾向（土星/宫主星落陷/压力结构 → 晚婚；"
                "木星/互换/顺相 → 较早或顺利）。\n"
                "2. 分析婚恋中遇到的主要障碍模式。\n"
                "3. 给出改善吸引力或时机的具体建议。"
            )
        elif status == "已婚":
            lines.append(
                "分析要点：\n"
                "1. 聚焦婚姻质量：伴侣相处模式、摩擦来源、情感需求是否被满足。\n"
                "2. 分析婚姻中的长期压力结构，以及如何缓和。\n"
                "3. 给出维护与深化婚姻关系的具体建议。"
            )
        elif status == "恋爱中":
            lines.append(
                "分析要点：\n"
                "1. 分析当前关系的发展潜力与障碍。\n"
                "2. 指出进入长期承诺前需要面对的核心课题。\n"
                "3. 给出推进关系或处理摩擦的具体建议。"
            )
        elif status == "离异":
            lines.append(
                "分析要点：\n"
                "1. 从星盘结构分析上段关系的模式与终结原因。\n"
                "2. 指出在新关系中需要注意突破的固有模式。\n"
                "3. 给出重建感情生活的具体路径。"
            )

    # ── 工作情境（意图推断）────────────────────────────────────────────────
    if "work" in topic_keys and context.work_intention:
        intention = context.work_intention
        lines.append(f"【用户工作关注点：{intention}】")
        lines.append(
            "重要指令：请先根据用户的关注点，结合星盘结构，主动推测用户当前最可能的工作处境"
            "（例如：正在找工作但屡屡碰壁、在职但晋升受阻、工作稳定但内心空洞等），"
            "然后从星盘相位中找到与该处境最相关的结构进行解读。语气积极向上，"
            "帮助用户看到星盘中真实存在的优势和出路，避免只说困难。\n"
        )
        if intention == "想找到合适的工作":
            lines.append(
                "聚焦方向：\n"
                "1. 从星盘判断此人最适合什么类型的工作环境和方向（独立 vs 团队、创意 vs 执行等）。\n"
                "2. 找出当前求职中最主要的障碍来自哪里（方向不清/自信不足/机会时机/表达问题）。\n"
                "3. 给出切实可行的破局第一步，指出星盘中哪个结构是当前最可调用的资源。"
            )
        elif intention == "希望职场晋升发展":
            lines.append(
                "聚焦方向：\n"
                "1. 分析此人在职场中的优势区间，以及晋升路上容易卡壳的地方。\n"
                "2. 从星盘结构判断目前的时机和方向是否有利于推进。\n"
                "3. 给出可以强化的具体行动，让晋升意图落地。"
            )
        elif intention == "工作与生活难以平衡":
            lines.append(
                "聚焦方向：\n"
                "1. 从星盘判断这种失衡是外部压力驱动还是内在模式导致。\n"
                "2. 指出最容易造成过载的星盘结构，以及对应的缓解方式。\n"
                "3. 给出在不牺牲职业发展的前提下找回平衡的具体路径。"
            )
        elif intention == "考虑转行或换赛道":
            lines.append(
                "聚焦方向：\n"
                "1. 从星盘评估此人是否适合当前所在行业，以及天赋更适合哪个方向。\n"
                "2. 判断转行的时机和风险，以及星盘中是否有支持转变的结构。\n"
                "3. 给出转行准备的具体步骤，先探索什么，再行动什么。"
            )
        else:  # 其他工作问题
            lines.append(
                "聚焦方向：\n"
                "1. 从星盘整体判断此人在工作领域目前面临的核心课题。\n"
                "2. 找出最影响工作状态的 1-2 个关键结构，深入解读。\n"
                "3. 给出当前阶段最重要的行动建议。"
            )

    return lines


def generate_multi_topic_prompt(
    chart: NatalChart,
    topic_keys: list[str],
    gender: str | None = None,
    context=None,
) -> tuple[str, str]:
    """
    Returns (system_prompt, user_prompt) ready to send to DeepSeek.
    context: optional TopicContext object with marriage_status / work_status.
    """
    valid_keys = [k for k in topic_keys if k in TOPIC_REGISTRY]
    if not valid_keys:
        raise ValueError(f"无效的 topic_keys: {topic_keys}")

    topic_labels = [TOPIC_REGISTRY[k].label for k in valid_keys]
    topic_house_parts: list[str] = []
    for k in valid_keys:
        td = TOPIC_REGISTRY[k]
        if k == "transformation":
            topic_house_parts.append("兴趣特长（不按固定宫位，按行星相位优势评估）")
            continue
        if chart.houses.get(td.house):
            topic_house_parts.append(
                f"{td.label}（{td.house}宫，宫主星为{PLANET_CN.get(chart.houses[td.house].ruler_name, '?')}）"
            )
    topic_house_summary = "、".join(topic_house_parts)

    structure_text, footnotes_text, support_items, pressure_items = _build_focused_structure(
        chart, valid_keys, gender
    )

    # Context-specific instructions
    ctx_lines = _build_context_instructions(valid_keys, context)

    user_prompt_parts = [
        f"用户想了解：{', '.join(topic_labels)}",
        f"主题 → 宫位 → 宫主星：{topic_house_summary}",
        "",
        "以下是针对所选主题的星盘结构数据（仅展示相关部分）：",
        "",
        structure_text,
    ]

    if footnotes_text:
        user_prompt_parts += [
            "【附：关键结构精确配置（供你参考，最多展示3处）】",
            footnotes_text,
            "",
        ]

    if pressure_items:
        user_prompt_parts += [
            "【主要压力结构汇总（供撰写建议时对齐）】",
        ] + [f"- {it}" for it in pressure_items[:5]]
        user_prompt_parts.append("")

    if support_items:
        user_prompt_parts += [
            "【星盘杠杆（建议来源）】",
        ] + [f"- {it}" for it in support_items[:3]]
        user_prompt_parts.append("")

    if ctx_lines:
        user_prompt_parts += ["【用户情境与针对性分析要求】"] + ctx_lines
        user_prompt_parts.append("")

    if "transformation" in valid_keys:
        age = _age_from_birth_date(chart.birth_date)
        age_line = f"{age}岁" if age is not None else "年龄未知"
        user_prompt_parts += [
            "【兴趣特长板块专用指令】",
            f"- 用户年龄：{age_line}",
            "- 此板块不要按8宫写，要按上方给出的“兴趣特长（非8宫逻辑）”数据来写。",
            "- 核心任务：先锁定“合相最多且位置最好的行星”，这是盘主最容易做得好、也更容易形成兴趣投入的方向。",
            "- 先解释：这个最强行星为什么代表该盘主的兴趣优势与幸运入口。",
            "- 再给出可尝试方向：请给出5-7个具体兴趣建议，必须落到可执行领域。",
            "- 如果用户已成年：兴趣建议可以覆盖更广范围，也可以包含需要花钱投入的方向，比如装备、课程、旅行、长期训练。",
            "- 如果用户未成年：建议以低门槛、小投入、可培养习惯为主，比如运动基础、阅读写作、手工、音乐启蒙、观察记录等。",
            "- 建议中请明确“先尝试什么，再迭代什么”，让用户能马上开始。",
            "",
        ]

    if len(valid_keys) > 1:
        user_prompt_parts += [
            f"用户共选择了 {len(valid_keys)} 个领域：{', '.join(topic_labels)}。",
            "请按系统 prompt 的多领域格式，为每个领域单独输出一个完整板块，板块之间用 --- 分隔。",
            "每个板块必须抓住该领域最重要的 1-2 个星盘结构深入解读，不要把所有领域混在一起泛泛而谈。",
            f"字数要求：每个领域板块严格控制在 500 字左右（±80字），{len(valid_keys)} 个领域合计约 {len(valid_keys) * 500} 字。",
            "语气温柔而直接，先说问题，后说路径。",
        ]
    else:
        user_prompt_parts += [
            "请按系统 prompt 的框架，为用户撰写一份关于上述主题的解读报告。",
            "字数要求：全文严格控制在 800 字左右（±100字），不得明显偏离。",
            "语气温柔而直接，先说问题，后说路径。",
        ]

    return SYSTEM_PROMPT, "\n".join(user_prompt_parts)
