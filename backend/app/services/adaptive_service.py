from app.schemas.learning import PracticeSlot, SkillInsight


def plan_practice(skills: list[SkillInsight]) -> list[PracticeSlot]:
    if not skills:
        return []
    priority = {"High": 3, "Medium": 2, "Low": 1}
    focus = {"Foundation needed": 4, "Developing": 3,
             "Unassessed": 2, "Proficient": 1, "Strong": 0}
    ranked = sorted(skills, key=lambda s: (
        -(priority.get(s.priority, 1) + focus[s.mastery]),
        s.evaluated_questions, s.skill.casefold()))
    counts = {s.skill: 0 for s in ranked}
    slots = []
    for index in range(5):
        # Reserve the final slot for an unrepresented skill when possible.
        unseen = [s for s in ranked if counts[s.skill] == 0]
        candidates = unseen if index == 4 and unseen else ranked
        chosen = max(candidates, key=lambda s: (
            (priority.get(s.priority, 1) + focus[s.mastery]) /
            (1 + counts[s.skill])))
        counts[chosen.skill] += 1
        slots.append(PracticeSlot(skill=chosen.skill, difficulty=chosen.difficulty))
    return slots
