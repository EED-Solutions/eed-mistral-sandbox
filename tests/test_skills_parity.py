from pathlib import Path


def _installed_skills(base: Path) -> set[str]:
    if not base.is_dir():
        return set()
    return {
        path.name
        for path in base.iterdir()
        if path.is_dir() and (path / "SKILL.md").is_file()
    }


def test_skills_present_in_both_agent_dirs() -> None:
    root = Path(__file__).parents[1]
    vibe_skills = _installed_skills(root / ".agents" / "skills")
    claude_skills = _installed_skills(root / ".claude" / "skills")

    assert vibe_skills, "no skills found in .agents/skills"
    assert claude_skills, "no skills found in .claude/skills"

    only_vibe = sorted(vibe_skills - claude_skills)
    only_claude = sorted(claude_skills - vibe_skills)
    assert vibe_skills == claude_skills, (
        f"skill mismatch - only in .agents/skills: {only_vibe}, "
        f"only in .claude/skills: {only_claude}"
    )
