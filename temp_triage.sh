cd /opt/ai-consultant
for st in stash@{0} stash@{1}; do
  echo "########## $st ##########"
  for f in $(git stash show --name-only $st); do
    if git diff --quiet --ignore-all-space --ignore-cr-at-eol main $st -- "$f" 2>/dev/null; then
      echo "SAME: $f"
    else
      echo "DIFF: $f"
    fi
  done
done
