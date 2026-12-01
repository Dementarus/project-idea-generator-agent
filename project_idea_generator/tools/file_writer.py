from pathlib import Path
from typing import Dict

OUTPUT_DIR = Path("outputs")


def save_plan_to_markdown(filename: str, markdown_content: str) -> Dict[str, str]:
    """Saves the final ranked project ideas and MVP checklist to a Markdown file in ./outputs/.

    Args:
        filename: The target Markdown filename (for example, 'azure-lab-plan.md').
        markdown_content: The complete formatted Markdown text to write to disk.

    Returns:
        A dictionary containing the save status and resolved file path.
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    if not safe_name.lower().endswith(".md"):
        safe_name = f"{safe_name}.md"

    target_path = OUTPUT_DIR / safe_name
    target_path.write_text(markdown_content, encoding="utf-8")

    return {
        "status": "saved",
        "path": str(target_path),
    }
