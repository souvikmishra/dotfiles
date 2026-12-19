#!/usr/bin/env bash
# Bisection script to find which test creates unwanted files/state
# Usage: ./find-polluter.sh <file_or_dir_to_check> <test_pattern>
# Example: ./find-polluter.sh '.git' 'src/**/*.test.ts'

set -e

if [ $# -ne 2 ]; then
  echo "Usage: $0 <file_to_check> <test_pattern>"
  echo "Example: $0 '.git' 'src/**/*.test.ts'"
  exit 1
fi

POLLUTION_CHECK="$1"
TEST_PATTERN="$2"

echo "🔍 Searching for test that creates: $POLLUTION_CHECK"
echo "Test pattern: $TEST_PATTERN"
echo ""

# A target that already exists would make every test look like the polluter
# (or hide the real one). Stop instead of deleting it.
if [ -e "$POLLUTION_CHECK" ]; then
  echo "⚠️  $POLLUTION_CHECK already exists. Move it aside and run again."
  exit 2
fi

# Get list of test files. find -path can't match '**/' against zero directories,
# so turn the glob into a regex: each '**/' matches zero or more directories,
# '*' and '?' stay within one path segment. A leading ./ is optional.
TEST_PATTERN="${TEST_PATTERN#./}"
TEST_REGEX="^$(printf '%s' "$TEST_PATTERN" | sed \
  -e 's/[.+(){}|^$\\]/\\&/g' \
  -e 's#\*\*/#@GLOBSTAR_DIR@#g' -e 's#\*\*#@GLOBSTAR@#g' \
  -e 's#\*#[^/]*#g' -e 's#?#[^/]#g' \
  -e 's#@GLOBSTAR_DIR@#(.*/)?#g' -e 's#@GLOBSTAR@#.*#g')\$"

# NUL-delimited so paths with spaces or glob characters stay whole.
TEST_FILES=()
while IFS= read -r -d '' f; do
  f="${f#./}"
  if [[ "$f" =~ $TEST_REGEX ]]; then TEST_FILES+=("$f"); fi
done < <(find . \( -name node_modules -o -name .git \) -prune -o -type f -print0)
TOTAL=${#TEST_FILES[@]}

echo "Found $TOTAL test files"
echo ""

if [ "$TOTAL" -eq 0 ]; then
  echo "⚠️  No files match $TEST_PATTERN, so nothing was tested."
  exit 2
fi

COUNT=0
for TEST_FILE in "${TEST_FILES[@]}"; do
  COUNT=$((COUNT + 1))

  echo "[$COUNT/$TOTAL] Testing: $TEST_FILE"

  # Run the test
  npm test "$TEST_FILE" > /dev/null 2>&1 || true

  # Check if pollution appeared
  if [ -e "$POLLUTION_CHECK" ]; then
    echo ""
    echo "🎯 FOUND POLLUTER!"
    echo "   Test: $TEST_FILE"
    echo "   Created: $POLLUTION_CHECK"
    echo ""
    echo "Pollution details:"
    ls -la "$POLLUTION_CHECK"
    echo ""
    echo "To investigate:"
    echo "  npm test \"$TEST_FILE\"    # Run just this test"
    echo "  cat \"$TEST_FILE\"         # Review test code"
    exit 1
  fi
done

echo ""
echo "✅ No polluter found - all tests clean!"
exit 0
