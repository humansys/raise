"""Regression tests for scaffold_skills(..., force=True) on stale skills (issue #142)."""

from __future__ import annotations

from pathlib import Path

from raise_cli.onboarding.skill_manifest import (
    SkillEntry,
    SkillManifest,
    compute_content_hash,
    load_skill_manifest,
    save_skill_manifest,
)
from raise_cli.onboarding.skills import scaffold_skills


def test_force_overwrites_legacy_stale_skill_without_manifest_entry(
    tmp_path: Path,
) -> None:
    """LEGACY skills whose on-disk body differs from bundled must be overwritten with force=True."""
    skill_name = "rai-initiative-shaped"
    skill_dir = tmp_path / ".claude" / "skills" / skill_name
    skill_dir.mkdir(parents=True)
    skill_md = skill_dir / "SKILL.md"
    stale_content = "---\nname: rai-initiative-shaped\n---\nSTALE BODY\n"
    skill_md.write_text(stale_content, encoding="utf-8")

    result = scaffold_skills(tmp_path, force=True)

    assert skill_name in result.skills_overwritten
    assert skill_name not in result.skills_current
    updated_content = skill_md.read_text(encoding="utf-8")
    assert updated_content != stale_content
    manifest = load_skill_manifest(tmp_path)
    assert manifest is not None
    assert manifest.skills[skill_name].sha256 == compute_content_hash(updated_content)


def test_force_overwrites_keep_user_stale_skill(tmp_path: Path) -> None:
    """KEEP_USER skills (manifest hash == bundled, on-disk differs) must be overwritten with force=True."""
    skill_name = "rai-initiative-shaped"
    # First install cleanly to get the bundled content and manifest hash
    scaffold_skills(tmp_path)
    skill_md = tmp_path / ".claude" / "skills" / skill_name / "SKILL.md"
    bundled_content = skill_md.read_text(encoding="utf-8")
    bundled_hash = compute_content_hash(bundled_content)

    # Replace on-disk file with stale body while manifest still records bundled_hash -> KEEP_USER
    stale_content = "---\nname: rai-initiative-shaped\n---\nSTALE BODY\n"
    skill_md.write_text(stale_content, encoding="utf-8")
    manifest = SkillManifest(
        skills={skill_name: SkillEntry(sha256=bundled_hash, version="3.1.7")}
    )
    save_skill_manifest(manifest, tmp_path)

    result = scaffold_skills(tmp_path, force=True)

    assert skill_name in result.skills_overwritten
    assert skill_name not in result.skills_current
    assert skill_md.read_text(encoding="utf-8") == bundled_content
