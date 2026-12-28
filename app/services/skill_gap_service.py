"""Transparent weighted skill-matching algorithm for the Skill Gap Analyzer."""

LEVEL_RANK = {
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
}

SKILL_ALIASES = {
    "js": "javascript",
    "html": "html5",
    "css": "css3",
    "bootstrap": "bootstrap 5",
    "rest api": "rest apis",
    "restful apis": "rest apis",
    "oop": "object-oriented programming",
    "dsa": "data structures",
    "ml": "machine learning",
    "scikit learn": "scikit-learn",
    "sklearn": "scikit-learn",
    "postgres": "postgresql",
    "auth": "authentication & security",
    "security": "authentication & security",
}


def normalize_skill_name(name: str) -> str:
    cleaned = " ".join((name or "").strip().lower().split())
    return SKILL_ALIASES.get(cleaned, cleaned)


def normalize_level(level: str) -> str:
    cleaned = (level or "intermediate").strip().lower()
    if cleaned in LEVEL_RANK:
        return cleaned.capitalize()
    return "Intermediate"


def compute_skill_gap(required_skills: list, user_skills: list[dict]) -> dict:
    """
    Calculate deterministic weighted skill match percentage and categorize skills.

    Args:
        required_skills: list of JobRoleSkill objects (or dicts with skill_name, weight, recommended_level, category)
        user_skills: list of {"name": str, "level": str}

    Returns:
        dict with match_percentage, matched, improvement, missing, earned_weight, total_weight
    """
    user_map: dict[str, str] = {}
    for item in user_skills:
        raw_name = item.get("name", "") if isinstance(item, dict) else str(item)
        raw_level = item.get("level", "Intermediate") if isinstance(item, dict) else "Intermediate"
        norm = normalize_skill_name(raw_name)
        if not norm:
            continue
        lvl = normalize_level(raw_level)
        # Keep highest level if duplicate entered
        if norm not in user_map or LEVEL_RANK[lvl.lower()] > LEVEL_RANK[user_map[norm].lower()]:
            user_map[norm] = lvl

    matched = []
    improvement = []
    missing = []
    total_weight = 0.0
    earned_weight = 0.0

    for req in required_skills:
        s_name = req.skill_name if hasattr(req, "skill_name") else req["skill_name"]
        weight = float(req.weight if hasattr(req, "weight") else req.get("weight", 3))
        rec_level = normalize_level(
            req.recommended_level if hasattr(req, "recommended_level") else req.get("recommended_level", "Intermediate")
        )
        category = req.category if hasattr(req, "category") else req.get("category", "Core")

        total_weight += weight
        norm_req = normalize_skill_name(s_name)

        if norm_req in user_map:
            user_lvl = user_map[norm_req]
            if LEVEL_RANK[user_lvl.lower()] >= LEVEL_RANK[rec_level.lower()]:
                earned_weight += weight
                matched.append({
                    "skill_name": s_name,
                    "weight": weight,
                    "user_level": user_lvl,
                    "recommended_level": rec_level,
                    "category": category,
                    "status": "matched",
                })
            else:
                earned_weight += weight * 0.6
                improvement.append({
                    "skill_name": s_name,
                    "weight": weight,
                    "user_level": user_lvl,
                    "recommended_level": rec_level,
                    "category": category,
                    "status": "improvement",
                })
        else:
            missing.append({
                "skill_name": s_name,
                "weight": weight,
                "user_level": None,
                "recommended_level": rec_level,
                "category": category,
                "status": "missing",
            })

    match_percentage = round((earned_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0

    return {
        "match_percentage": match_percentage,
        "earned_weight": round(earned_weight, 1),
        "total_weight": round(total_weight, 1),
        "matched": matched,
        "improvement": improvement,
        "missing": missing,
    }


def build_deterministic_fallback_insights(role_title: str, gap_result: dict) -> dict:
    """Provide transparent rule-based strengths, recommendations, and roadmap when AI is unavailable."""
    matched = gap_result["matched"]
    improvement = gap_result["improvement"]
    missing = gap_result["missing"]

    strengths = []
    if matched:
        top = ", ".join(s["skill_name"] for s in matched[:4])
        strengths.append(f"Strong foundation in {top} for {role_title}.")
    if improvement:
        strengths.append(
            f"Existing exposure to {', '.join(s['skill_name'] for s in improvement[:3])} that can be leveled up quickly."
        )
    if not strengths:
        strengths.append(f"Starting fresh on {role_title} — focus on core high-weight skills first.")

    recommendations = []
    for s in sorted(missing, key=lambda x: x["weight"], reverse=True)[:3]:
        recommendations.append(
            f"Prioritize learning {s['skill_name']} (target: {s['recommended_level']}, priority weight {int(s['weight'])}/5)."
        )
    for s in improvement[:2]:
        recommendations.append(
            f"Advance {s['skill_name']} from {s['user_level']} to {s['recommended_level']} through a hands-on mini-project."
        )

    prioritized = sorted(missing, key=lambda x: x["weight"], reverse=True) + improvement
    roadmap = []
    chunk_size = max(1, (len(prioritized) + 3) // 4) if prioritized else 1
    for week_idx in range(1, 5):
        slice_items = prioritized[(week_idx - 1) * chunk_size : week_idx * chunk_size]
        if slice_items:
            names = [s["skill_name"] for s in slice_items]
            roadmap.append({
                "week": f"Week {week_idx}",
                "focus": f"Build proficiency in {', '.join(names)}",
                "tasks": [
                    f"Study core concepts and official documentation for {names[0]}.",
                    f"Complete 2–3 practical exercises applying {', '.join(names)}.",
                ],
                "milestone": f"Push a small practice repo demonstrating {', '.join(names)}.",
            })
        else:
            roadmap.append({
                "week": f"Week {week_idx}",
                "focus": f"Mock interviews & portfolio polish for {role_title}",
                "tasks": [
                    "Review key projects and prepare concise STAR explanations.",
                    "Complete a timed mock interview in Interview Prep.",
                ],
                "milestone": "Achieve 7.5+ average score in mock interview practice.",
            })

    return {
        "strengths": strengths,
        "recommendations": recommendations,
        "roadmap": roadmap,
    }
