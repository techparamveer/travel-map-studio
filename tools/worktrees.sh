#!/bin/sh
# Restore independent folders from the three study branches on GitHub.
set -eu
cd "$(git rev-parse --show-toplevel)"
mkdir -p .local/trees
for name in 01-original 02-bounce 03-avalon; do
  branch="studies/$name"
  dest="$PWD/.local/trees/$name"
  if git worktree list --porcelain | grep -Fxq "branch refs/heads/$branch"; then
    continue
  fi
  if ! git show-ref --verify --quiet "refs/heads/$branch"; then
    if ! git show-ref --verify --quiet "refs/remotes/origin/$branch"; then
      git fetch origin "refs/heads/$branch:refs/remotes/origin/$branch"
    fi
    git branch "$branch" "refs/remotes/origin/$branch"
  fi
  git worktree add "$dest" "$branch"
done
git worktree list
