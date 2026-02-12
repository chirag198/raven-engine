"""GitHub PR tools: create branch, commit files, open pull request.

Used by code and API mitigation flows. Token from request or env GITHUB_TOKEN.
Optional mock/dry run: write patch to local path and return fake PR URL.
"""

import base64
import os
from typing import Any

import requests

from src.utils.logger import get_logger

logger = get_logger(__name__)

GITHUB_API = "https://api.github.com"


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
    }


def _get_token(token: str | None = None) -> str | None:
    return token or os.getenv("GITHUB_TOKEN")


def get_default_branch(owner: str, repo: str, token: str | None = None) -> str:
    """Get default branch name (e.g. main)."""
    t = _get_token(token)
    if not t:
        raise ValueError("GITHUB_TOKEN required")
    r = requests.get(
        f"{GITHUB_API}/repos/{owner}/{repo}",
        headers=_headers(t),
        timeout=30,
    )
    r.raise_for_status()
    return r.json().get("default_branch", "main")


def get_sha_for_ref(owner: str, repo: str, ref: str, token: str | None = None) -> str:
    """Get commit SHA for a ref (e.g. heads/main)."""
    t = _get_token(token)
    if not t:
        raise ValueError("GITHUB_TOKEN required")
    r = requests.get(
        f"{GITHUB_API}/repos/{owner}/{repo}/git/ref/{ref}",
        headers=_headers(t),
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["object"]["sha"]


def create_branch(
    owner: str,
    repo: str,
    branch_name: str,
    from_ref: str = "main",
    token: str | None = None,
) -> str:
    """Create a new branch from from_ref. Returns the new branch ref SHA (commit)."""
    t = _get_token(token)
    if not t:
        raise ValueError("GITHUB_TOKEN required")
    ref_sha = get_sha_for_ref(owner, repo, f"heads/{from_ref}", token=t)
    r = requests.post(
        f"{GITHUB_API}/repos/{owner}/{repo}/git/refs",
        headers=_headers(t),
        json={"ref": f"refs/heads/{branch_name}", "sha": ref_sha},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["object"]["sha"]


def commit_files(
    owner: str,
    repo: str,
    branch: str,
    files: list[dict[str, Any]],
    message: str,
    token: str | None = None,
) -> str:
    """Commit file changes to branch. files: [{"path": "a/b.txt", "content": "base64 or str", "mode": "100644"}]. Returns new commit SHA."""
    t = _get_token(token)
    if not t:
        raise ValueError("GITHUB_TOKEN required")
    base_sha = get_sha_for_ref(owner, repo, f"heads/{branch}", token=t)

    # Get base tree
    r = requests.get(
        f"{GITHUB_API}/repos/{owner}/{repo}/git/commits/{base_sha}",
        headers=_headers(t),
        timeout=30,
    )
    r.raise_for_status()
    base_tree_sha = r.json()["tree"]["sha"]

    # Create blobs and build tree
    tree_entries = []
    for f in files:
        path = f.get("path")
        content = f.get("content")
        if path is None or content is None:
            continue
        if isinstance(content, str) and not content.startswith("base64:"):
            content = base64.b64encode(content.encode("utf-8")).decode("ascii")
        elif isinstance(content, str) and content.startswith("base64:"):
            content = content[7:]
        r_blob = requests.post(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/blobs",
            headers=_headers(t),
            json={"content": content, "encoding": "base64"},
            timeout=30,
        )
        r_blob.raise_for_status()
        sha = r_blob.json()["sha"]
        tree_entries.append({"path": path, "mode": f.get("mode", "100644"), "type": "blob", "sha": sha})

    r_tree = requests.post(
        f"{GITHUB_API}/repos/{owner}/{repo}/git/trees",
        headers=_headers(t),
        json={"base_tree": base_tree_sha, "tree": tree_entries},
        timeout=30,
    )
    r_tree.raise_for_status()
    new_tree_sha = r_tree.json()["sha"]

    r_commit = requests.post(
        f"{GITHUB_API}/repos/{owner}/{repo}/git/commits",
        headers=_headers(t),
        json={"message": message, "tree": new_tree_sha, "parents": [base_sha]},
        timeout=30,
    )
    r_commit.raise_for_status()
    new_commit_sha = r_commit.json()["sha"]

    r_ref = requests.patch(
        f"{GITHUB_API}/repos/{owner}/{repo}/git/refs/heads/{branch}",
        headers=_headers(t),
        json={"sha": new_commit_sha},
        timeout=30,
    )
    r_ref.raise_for_status()
    return new_commit_sha


def open_pull_request(
    owner: str,
    repo: str,
    head: str,
    base: str,
    title: str,
    body: str = "",
    token: str | None = None,
) -> dict[str, Any]:
    """Open a pull request. head = branch name, base = target branch. Returns PR dict with html_url."""
    t = _get_token(token)
    if not t:
        raise ValueError("GITHUB_TOKEN required")
    r = requests.post(
        f"{GITHUB_API}/repos/{owner}/{repo}/pulls",
        headers=_headers(t),
        json={"title": title, "body": body, "head": head, "base": base},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def create_pr_with_changes(
    owner: str,
    repo: str,
    branch_name: str,
    title: str,
    body: str,
    files: list[dict[str, Any]],
    base_branch: str | None = None,
    token: str | None = None,
    dry_run: bool = False,
    dry_run_output_path: str | None = None,
) -> dict[str, Any]:
    """Create branch, commit files, open PR. If dry_run, write files to dry_run_output_path and return mock result."""
    t = _get_token(token)
    if dry_run:
        if dry_run_output_path:
            os.makedirs(dry_run_output_path, exist_ok=True)
            for f in files:
                path = os.path.join(dry_run_output_path, f.get("path", "unknown"))
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                content = f.get("content", "")
                if isinstance(content, str) and content.startswith("base64:"):
                    import base64 as b64
                    content = b64.b64decode(content[7:]).decode("utf-8")
                with open(path, "w", encoding="utf-8") as fp:
                    fp.write(content)
        return {
            "html_url": "https://github.com/dry-run/pr-mock",
            "number": 0,
            "state": "open",
            "dry_run": True,
            "message": "Dry run: changes written to local path; no PR created.",
        }
    if not t:
        raise ValueError("GITHUB_TOKEN required for PR creation")
    base = base_branch or get_default_branch(owner, repo, token=t)
    create_branch(owner, repo, branch_name, from_ref=base, token=t)
    commit_files(owner, repo, branch_name, files, message=title, token=t)
    pr = open_pull_request(
        owner, repo, head=branch_name, base=base, title=title, body=body, token=t
    )
    return pr
