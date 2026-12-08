#!/usr/bin/env bash
# Upepo Labs, Security Lab 1: builds the Lipa Haraka practice repository.
# Every key in this repository is FAKE. It looks real on purpose, so the
# scanner has something to find. Nothing here works against any service.
set -euo pipefail

DIR="${1:-lipa-haraka-api}"
if [ -e "$DIR" ]; then
  echo "$DIR already exists. Delete it or pass another folder name." >&2
  exit 1
fi
mkdir "$DIR" && cd "$DIR"
git init -q -b main
git config user.name "Lipa Haraka Dev"
git config user.email "dev@lipa-haraka.example"

commit() { GIT_AUTHOR_DATE="$1" GIT_COMMITTER_DATE="$1" git commit -q -m "$2"; }

# The fake keys are joined from two pieces here, so this script never
# contains a complete key-shaped string (and secret scanners on the Upepo
# Labs repository stay quiet). The repository it builds has the full keys.
FAKE_AWS_ID="AKIA""Q7LMZ2RTXB4KPW3N"
FAKE_AWS_SECRET="wJ9tq3Lr8vXz2PkY7""mNc4Hs6Bd1Fg5Qe0Ta8Uo2R"
FAKE_GH_TOKEN="ghp_""R8kV2mQ7xT4nW9pL3sZ6yB1cH5dJ0fG2aE7u"
FAKE_FIXTURE_ID="AKIA""ZZTESTFIXTUREZZ2"

# 1. The first version of the API.
cat > package.json <<'EOF'
{
  "name": "lipa-haraka-api",
  "version": "0.1.0",
  "private": true,
  "main": "app.js",
  "scripts": { "start": "node app.js", "test": "node tests/run.js" }
}
EOF
cat > app.js <<'EOF'
// Lipa Haraka: a tiny payments API used by small shops.
const http = require("http");
const config = require("./config");

http.createServer((req, res) => {
  res.setHeader("Content-Type", "application/json");
  res.end(JSON.stringify({ service: "lipa-haraka", region: config.region }));
}).listen(3000, () => console.log("Lipa Haraka API on http://localhost:3000"));
EOF
cat > config.js <<'EOF'
module.exports = {
  region: "af-south-1",
};
EOF
cat > README.md <<'EOF'
# Lipa Haraka API

Payments for small shops. Run `npm start`.
EOF
git add . && commit "2026-09-01T09:00:00+03:00" "Initial API"

# 2. Someone adds cloud credentials in a .env file and commits it.
cat > .env <<EOF
AWS_ACCESS_KEY_ID=$FAKE_AWS_ID
AWS_SECRET_ACCESS_KEY=$FAKE_AWS_SECRET
AWS_REGION=af-south-1
EOF
git add .env && commit "2026-09-03T17:42:00+03:00" "Add AWS settings for receipts bucket"

# 3. A GitHub token is pasted straight into the code to "fix the build".
cat > config.js <<EOF
module.exports = {
  region: "af-south-1",
  // TODO move this somewhere safer
  githubToken: "$FAKE_GH_TOKEN",
};
EOF
git add config.js && commit "2026-09-04T11:05:00+03:00" "Fix release download"

# 4. The .env file is deleted: everyone assumes the problem is gone.
git rm -q .env && commit "2026-09-04T11:20:00+03:00" "Remove .env (oops)"

# 5. Tests with a deliberately fake key in a fixture.
mkdir -p tests/fixtures
cat > tests/fixtures/sample.env <<EOF
# Test fixture: a made-up key used only to test the config loader.
AWS_ACCESS_KEY_ID=$FAKE_FIXTURE_ID
EOF
cat > tests/run.js <<'EOF'
const fs = require("fs");
const text = fs.readFileSync(__dirname + "/fixtures/sample.env", "utf8");
if (!/AWS_ACCESS_KEY_ID=/.test(text)) throw new Error("fixture missing");
console.log("tests passed");
EOF
git add tests && commit "2026-09-10T10:00:00+03:00" "Add config loader tests"

echo
echo "Created $(pwd) with $(git rev-list --count HEAD) commits."
echo "Every key in it is fake. Next: cd $DIR && git log --oneline"
