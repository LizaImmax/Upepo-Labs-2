#!/usr/bin/env bash
# Upepo Labs - GCP Lab 5: The Security Review Before the Funding Round
#
# Recreates the state of Soko Hub's Google Cloud project "as inherited":
# three over-privileged service accounts, a downloaded service account key,
# and a bucket of customer exports that is readable by anyone on the internet.
#
# Everything here is DELIBERATELY INSECURE so you can find and fix it.
# Run it only in your own lab project, and run the lab's clean-up afterwards.
# All customer data below is fictional.
set -uo pipefail

PROJECT=$(gcloud config get-value project 2>/dev/null)
if [ -z "$PROJECT" ]; then echo "No project set. Run: gcloud config set project YOUR_PROJECT_ID"; exit 1; fi
echo "Seeding Soko Hub's inherited mess into project: $PROJECT"

CI_SA="soko-ci-deployer@$PROJECT.iam.gserviceaccount.com"
AN_SA="soko-analytics@$PROJECT.iam.gserviceaccount.com"
TU_SA="tunde-contractor@$PROJECT.iam.gserviceaccount.com"
EXPORTS="gs://soko-customer-exports-$PROJECT"
ANALYTICS="gs://soko-analytics-$PROJECT"

gcloud services enable iam.googleapis.com cloudresourcemanager.googleapis.com \
  storage.googleapis.com logging.googleapis.com --quiet

echo "== Service accounts"
gcloud iam service-accounts create soko-ci-deployer --display-name="CI deployer (set up 2024, 'temporary' Owner)" --quiet 2>/dev/null || echo "   soko-ci-deployer already exists"
gcloud iam service-accounts create soko-analytics --display-name="Sales dashboard" --quiet 2>/dev/null || echo "   soko-analytics already exists"
gcloud iam service-accounts create tunde-contractor --display-name="Tunde - freelance developer (contract ended March)" --quiet 2>/dev/null || echo "   tunde-contractor already exists"
sleep 10  # new service accounts take a few seconds to be usable in IAM policies

echo "== Project roles (far too broad)"
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$CI_SA" --role=roles/owner --condition=None --quiet >/dev/null && echo "   $CI_SA -> roles/owner"
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$AN_SA" --role=roles/editor --condition=None --quiet >/dev/null && echo "   $AN_SA -> roles/editor"
gcloud projects add-iam-policy-binding "$PROJECT" --member="serviceAccount:$TU_SA" --role=roles/editor --condition=None --quiet >/dev/null && echo "   $TU_SA -> roles/editor"

echo "== Buckets"
TMP=$(mktemp -d)
cat > "$TMP/customers-2026-11.csv" <<'CSV'
customer_id,name,email,phone,city,lifetime_spend_ngn
C1001,Chiamaka Eze,chiamaka.eze@example.com,+234 800 000 0101,Lagos,184500
C1002,Ibrahim Musa,ibrahim.musa@example.com,+234 800 000 0102,Abuja,96200
C1003,Funmilayo Adeyemi,funmi.adeyemi@example.com,+234 800 000 0103,Ibadan,251000
C1004,Emeka Nwosu,emeka.nwosu@example.com,+234 800 000 0104,Enugu,43800
C1005,Aisha Bello,aisha.bello@example.com,+234 800 000 0105,Kano,129900
C1006,Tobi Ogunleye,tobi.ogunleye@example.com,+234 800 000 0106,Lagos,77300
C1007,Ngozi Okonkwo,ngozi.okonkwo@example.com,+234 800 000 0107,Port Harcourt,312450
C1008,Yusuf Abdullahi,yusuf.abdullahi@example.com,+234 800 000 0108,Kaduna,58100
CSV
cat > "$TMP/daily-sales-2026-11.csv" <<'CSV'
date,orders,revenue_ngn
2026-11-01,412,6180000
2026-11-02,388,5730000
2026-11-03,455,6905000
CSV
gcloud storage buckets create "$EXPORTS" --location=us-central1 --uniform-bucket-level-access --quiet 2>/dev/null || echo "   $EXPORTS already exists"
gcloud storage buckets create "$ANALYTICS" --location=us-central1 --uniform-bucket-level-access --quiet 2>/dev/null || echo "   $ANALYTICS already exists"
gcloud storage cp "$TMP/customers-2026-11.csv" "$EXPORTS/" --quiet
gcloud storage cp "$TMP/daily-sales-2026-11.csv" "$ANALYTICS/" --quiet
rm -rf "$TMP"

echo "== Making the customer exports bucket public (the 'quick fix' for a partner in 2025)"
if gcloud storage buckets add-iam-policy-binding "$EXPORTS" --member=allUsers \
     --role=roles/storage.objectViewer --quiet >/dev/null 2>&1; then
  echo "   $EXPORTS is now readable by allUsers"
else
  echo "   NOTE: could not make the bucket public. Your organization probably enforces"
  echo "   public access prevention, which is good! Read Block 2 anyway."
fi

echo "== Creating a long-lived key for the CI deployer (the kind that ends up on GitHub)"
if gcloud iam service-accounts keys create "$HOME/soko-ci-key.json" --iam-account="$CI_SA" --quiet >/dev/null 2>&1; then
  echo "   Key saved to $HOME/soko-ci-key.json"
else
  echo "   NOTE: key creation was blocked. Your organization probably enforces"
  echo "   iam.disableServiceAccountKeyCreation, which is good! Read Block 4 anyway."
fi

echo
echo "Done. Soko Hub's project now looks like it did when you were hired."
echo "Start the review with Block 1."
