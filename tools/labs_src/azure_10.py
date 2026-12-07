BASE = "https://upepo-labs-2.immaxliza.workers.dev/assets/labs/azure/mkopo-app"
LAB = {
"provider": "azure", "num": 10,
"title": "The Bank's Key Rotation Audit",
"description": "A scenario-based Azure lab: Azure Key Vault with RBAC, managed identities, Key Vault references in App Service, secret rotation and soft-delete recovery for a credit company facing an audit.",
"eyebrow": "Foundational • Microsoft Azure • Security &amp; Secrets",
"hero": "A digital-credit company fails a bank's audit because its SMS provider key sits in plain text where anyone with portal access can read it. Move the key into Key Vault, let the app fetch it with its own managed identity, rotate it without a code change, and recover it after an accidental delete.",
"maps_to": "AZ-900 Domain 2 (Azure Architecture &amp; Services: Key Vault, Microsoft Entra ID) and AZ-104 (manage identities and governance: RBAC, managed identities)",
"time": "100–120 Minutes", "cost_meta": "~$0.05–0.20 if cleaned up the same day", "level": "Foundational",
"builds_on": "Azure Lab 2 (identity and RBAC) and Azure Lab 9 (app settings and monitoring). Today: the settings that must never be seen.",
"prep": [
 "Your Azure free account with Cloud Shell (Bash)",
 "Owner rights on your subscription (true for a free account you created yourself)",
 f'The Mkopo SMS service (you\'ll download it in Block 1). For reference: <a class="download-link" href="assets/labs/azure/mkopo-app/server.js" download>server.js</a>, <a class="download-link" href="assets/labs/azure/mkopo-app/package.json" download>package.json</a>',
 "About 2 hours",
],
"before_start": ("Set Your Variables", """<pre>RG=rg-mkopo-secrets
LOC=southafricanorth
APP=mkopo-sms-$RANDOM           # must be unique across Azure
KV=kv-mkopo-$RANDOM             # 3–24 letters, numbers and hyphens, unique across Azure
ME=$(az ad signed-in-user show --query id -o tsv)
echo "App: $APP  Vault: $KV  Me: $ME"
az group create --name $RG --location $LOC --tags client=mkopo -o none</pre>
<div class="success-card">✅ Check: three values print, the last one a GUID (your user's object ID). Write the app and vault names down.</div>"""),
"context": ("Secrets Don't Belong in Settings", [
 "Every app has secrets: database passwords, API keys, signing certificates. The easy place to put them is wherever configuration goes: a file in the code, an environment variable, an app setting. The trouble is that everyone who can read configuration can then read the secret, every copy of the code carries it, and changing it means touching every place it was pasted.",
 "A <strong>secrets manager</strong> keeps secrets in one guarded place, logs who reads them, keeps old versions, and lets apps fetch them at run time using an identity of their own rather than a password. In Azure, that's <strong>Key Vault</strong>, and the identity is a <strong>managed identity</strong>: credentials Azure creates, rotates and never shows to anyone.",
]),
"scenario": ("The Auditor's Finding", [
 "Mkopo Credit lends small amounts to market traders through a mobile app. When a repayment is due, an SMS reminder goes out through a bulk SMS provider whose API key is the company's most sensitive credential: anyone holding it can send messages in Mkopo's name.",
 "Mkopo is partnering with a commercial bank, and the bank's auditor, Grace Achieng, reviewed their Azure setup. Finding 4 of her report reads: <em>\"The SMS provider API key is stored in plain text in App Service application settings, visible to all eleven staff with Contributor access. The key has not been changed since 2023. There is no record of who has viewed it.\"</em>",
 "The CTO, Daniel Kiprop, has until Friday to close the finding: <em>\"I need the key out of the settings, a way to change it without redeploying, and proof of who can read it.\"</em>",
]),
"mission": ("Vault It, Grant It, Rotate It, Recover It", "Store Mkopo's SMS key in an Azure Key Vault that uses Azure RBAC, give the app a managed identity with read-only access to secrets, replace the plain-text setting with a Key Vault reference, rotate the key without changing code, and prove that an accidental deletion can be undone."),
"decide": [
 "Who should be able to read a secret, who should be able to change it, and why are those different roles?",
 "Why is an app identity that has no password safer than an app holding a password to fetch its other passwords?",
 "What has to happen for a running app to pick up a rotated secret?",
 "What protects a vault from an accidental (or malicious) deletion?",
],
"services": ("Key Vault and Managed Identities", [
 "<strong>Azure Key Vault</strong>: a managed service for storing secrets, encryption keys and certificates, with access control, versioning and audit logs.",
 "<strong>Azure RBAC for Key Vault</strong>: the recommended permission model. Data roles such as <em>Key Vault Secrets User</em> (read) and <em>Key Vault Secrets Officer</em> (manage) are assigned like any other Azure role.",
 "<strong>Managed identity</strong>: an identity in Microsoft Entra ID that Azure creates for a resource. The resource can request tokens with it; nobody ever sees a password.",
 "<strong>Key Vault reference</strong>: an App Service setting whose value is a pointer, <code>@Microsoft.KeyVault(...)</code>. App Service fetches the real secret with the app's identity and hands it to the app as an ordinary environment variable.",
 "<strong>Soft delete</strong>: deleted secrets and vaults are kept for a retention period and can be recovered. <strong>Purge protection</strong> additionally stops anyone permanently deleting them early.",
 "<strong>Microsoft Defender for Cloud</strong>: checks your resources against security recommendations, such as \"Key vaults should have deletion protection enabled\".",
], "AWS: Key Vault secrets ≈ Secrets Manager, managed identity ≈ IAM role attached to a service. Google Cloud: Secret Manager, with service accounts attached to Cloud Run or Compute Engine."),
"glossary": [
 "<strong>Secret</strong>: any value that grants access if someone else learns it: passwords, API keys, connection strings",
 "<strong>Control plane vs data plane</strong>: managing the vault itself (create, delete, change settings) vs working with what's inside it (read or write secrets). Owning the vault doesn't automatically let you read its secrets",
 "<strong>Principal</strong>: anything that can be granted access: a user, a group, or an app's identity",
 "<strong>Least privilege</strong>: give each principal only the access it needs. The app reads; only people who rotate keys write",
 "<strong>Secret version</strong>: each time you set a secret, Key Vault keeps the old value as a previous version",
 "<strong>Rotation</strong>: replacing a secret with a new value on a schedule or after a suspected leak",
 "<strong>Propagation delay</strong>: role assignments can take a minute or more to take effect",
 "<strong>Audit trail</strong>: a record of who did what and when; Key Vault can send one to Log Analytics",
],
"architecture": """ BEFORE (audit finding 4)                     AFTER
 App Service settings                          App Service setting
   SMS_API_KEY = sk_live_… (plain text)          SMS_API_KEY = @Microsoft.KeyVault(VaultName=kv-mkopo-NNNN;SecretName=sms-api-key)
   visible to 11 Contributors                        │ resolved at start-up using the app's managed identity
                                                     ▼
                                               Key Vault kv-mkopo-NNNN (Azure RBAC, soft delete)
                                                 └─ secret sms-api-key: v1, v2 (rotated)
                                               Roles:  app identity → Key Vault Secrets User (read only)
                                                       you          → Key Vault Secrets Officer (manage)""",
"before_build": ("Who Needs Which Access?", """<table>
<thead><tr><th>Who</th><th>Needs to</th><th>Role at the vault</th></tr></thead>
<tbody>
<tr><td>The SMS app</td><td>Read the current key</td><td>Key Vault Secrets User</td></tr>
<tr><td>The security lead who rotates keys</td><td>Create new versions, recover deletions</td><td>Key Vault Secrets Officer</td></tr>
<tr><td>Developers</td><td>Deploy code</td><td>None on the vault</td></tr>
<tr><td>The auditor</td><td>See who did what</td><td>Read access to the audit logs, not the secrets</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> today, everyone who can deploy can read the key. After this lab, deploying and reading are different permissions held by different identities.</p></div>""",
 "Grace's finding names eleven staff with Contributor access. In your own words, explain why moving the key into Key Vault reduces that number, and to whom."),
"blocks": [
{"title": "Reproduce the Audit Finding", "short": "The Finding",
 "why": "Start where Mkopo is today: the app deployed with its key pasted into an app setting. Then you'll do what the auditor did, and read it back with one command.",
 "do": f"""<ol>
<li>Download and deploy the app (3–5 minutes):</li>
</ol>
<pre>mkdir -p ~/mkopo &amp;&amp; cd ~/mkopo
BASE={BASE}
curl -fsSO $BASE/server.js
curl -fsSO $BASE/package.json
az webapp up --name $APP --resource-group $RG --location $LOC \\
  --sku B1 --os-type Linux --runtime "NODE:22-lts"</pre>
<ol start="2">
<li>Configure it the way Mkopo did, with the key in plain text:</li>
</ol>
<pre>az webapp config appsettings set -g $RG -n $APP --settings SMS_API_KEY=sk_live_mkopo_7Q2X9_v1a3 -o none
sleep 30; curl -s https://$APP.azurewebsites.net/health; echo</pre>
<ol start="3">
<li>Now be the auditor. Anyone with Contributor access can run:</li>
</ol>
<pre>az webapp config appsettings list -g $RG -n $APP --query "[?name=='SMS_API_KEY'].value" -o tsv</pre>""",
 "expected": """<pre>{"status":"ok","smsKey":"loaded","key":"sk_live_…v1a3"}
sk_live_mkopo_7Q2X9_v1a3</pre><p>The app shows only part of the key, but the platform shows all of it to anyone who asks.</p>""",
 "check": "The app reports the key as loaded, and the settings list prints the full key.",
 "evidence": [("shot", "block-1", "the full key printed from the app settings"),
              ("doc", "Block 1 - The Risk", "Name two ways the plain-text key could leave Mkopo without anyone noticing.")]},
{"title": "The Debug Moment: You Own the Vault but Can't Use It", "short": "Debug: RBAC",
 "why": "You'll create a vault that uses Azure RBAC. You're the subscription Owner, so you'd expect to be able to add a secret. You can't. Owning the vault is control-plane access; secrets are data-plane access and need a data role. This separation is the whole point: an administrator of the infrastructure isn't automatically a reader of secrets.",
 "do": """<ol>
<li>Create the vault with RBAC and a short soft-delete retention (keeps the clean-up quick):</li>
</ol>
<pre>az keyvault create -g $RG --name $KV --location $LOC \\
  --enable-rbac-authorization true --retention-days 7 -o none
KVID=$(az keyvault show --name $KV --query id -o tsv)</pre>
<ol start="2">
<li>Try to store the key:</li>
</ol>
<pre>az keyvault secret set --vault-name $KV --name sms-api-key --value sk_live_mkopo_7Q2X9_v1a3 -o none</pre>""",
 "expected": "<pre>(Forbidden) Caller is not authorized to perform action on resource.\n...\nAction: 'Microsoft.KeyVault/vaults/secrets/setSecret/action'</pre><p>The wording may vary. The important part is <em>Forbidden</em> and the data action it names.</p>",
 "check": "You've seen the Forbidden error.",
 "evidence": [("doc", "Block 2 - Control Plane vs Data Plane", "Why is it good that a subscription Owner can't read secrets by default? Who at Mkopo benefits from this?")]},
{"title": "Grant Yourself the Officer Role and Store the Secret", "short": "Store Secret",
 "why": "Give yourself <em>Key Vault Secrets Officer</em>, scoped to this one vault, not the whole subscription. Then store the key. Role assignments can take a minute or two to take effect, so you'll retry until it works.",
 "do": """<ol>
<li>Assign the role at the vault's scope:</li>
</ol>
<pre>az role assignment create --role "Key Vault Secrets Officer" --assignee-object-id $ME \\
  --assignee-principal-type User --scope $KVID -o none</pre>
<ol start="2">
<li>Wait about a minute, then store the key (if you still get Forbidden, wait another minute and run it again):</li>
</ol>
<pre>az keyvault secret set --vault-name $KV --name sms-api-key --value sk_live_mkopo_7Q2X9_v1a3 \\
  --query "{name:name, version:id}" -o table</pre>""",
 "expected": """<pre>Name         Version
-----------  ----------------------------------------------------------------------------------------
sms-api-key  https://kv-mkopo-NNNN.vault.azure.net/secrets/sms-api-key/3f9c…</pre>""",
 "check": "The secret is created and has a version ID at the end of its URL.",
 "evidence": [("shot", "block-3", "the stored secret and its version")]},
{"title": "Give the App an Identity and Point It at the Vault", "short": "Identity &amp; Reference",
 "why": "The app needs to read the secret without holding a password. A system-assigned managed identity gives it one. Then you replace the plain-text setting with a Key Vault reference. You'll do this in the order a hurried engineer would, before granting the identity any access, and see what that looks like.",
 "do": """<ol>
<li>Turn on the app's managed identity:</li>
</ol>
<pre>APPPID=$(az webapp identity assign -g $RG -n $APP --query principalId -o tsv)
echo $APPPID</pre>
<ol start="2">
<li>Replace the plain-text value with a Key Vault reference (versionless, so it follows the latest version):</li>
</ol>
<pre>az webapp config appsettings set -g $RG -n $APP \\
  --settings "SMS_API_KEY=@Microsoft.KeyVault(VaultName=$KV;SecretName=sms-api-key)" -o none
sleep 30; curl -s https://$APP.azurewebsites.net/health; echo</pre>
<ol start="3">
<li>In the portal: web app → <strong>Settings → Environment variables</strong> → <code>SMS_API_KEY</code>. The source says <em>Key vault</em> with a red error status.</li>
</ol>""",
 "expected": """<pre>{"status":"degraded","smsKey":"unresolved","key":"Key Vault reference not resolved"}</pre><p>When App Service can't resolve a reference, the app receives the reference text itself instead of the secret. Mkopo's app spots that and pauses SMS reminders rather than sending with a broken key.</p>""",
 "check": "The app reports <code>unresolved</code> and the portal shows the reference in an error state.",
 "evidence": [("shot", "block-4", "the Key Vault reference error in Environment variables")]},
{"title": "Grant Read-Only Access and Watch It Resolve", "short": "Least Privilege",
 "why": "The app's identity needs to read secrets, and nothing more: <em>Key Vault Secrets User</em> on this vault only. After the role takes effect, a restart makes App Service fetch the reference again.",
 "do": """<ol>
<li>Grant the app identity read-only access:</li>
</ol>
<pre>az role assignment create --role "Key Vault Secrets User" --assignee-object-id $APPPID \\
  --assignee-principal-type ServicePrincipal --scope $KVID -o none</pre>
<ol start="2">
<li>Wait about 2 minutes, then restart and check (if it's still <code>unresolved</code>, wait a minute and restart again):</li>
</ol>
<pre>az webapp restart -g $RG -n $APP
sleep 45; curl -s https://$APP.azurewebsites.net/health; echo</pre>
<ol start="3">
<li>Repeat the auditor's command from Block 1:</li>
</ol>
<pre>az webapp config appsettings list -g $RG -n $APP --query "[?name=='SMS_API_KEY'].value" -o tsv
az role assignment list --scope $KVID --query "[].{who:principalName, type:principalType, role:roleDefinitionName}" -o table</pre>""",
 "expected": """<pre>{"status":"ok","smsKey":"loaded","key":"sk_live_…v1a3"}
@Microsoft.KeyVault(VaultName=kv-mkopo-NNNN;SecretName=sms-api-key)

Who                                   Type              Role
------------------------------------  ----------------  -------------------------
you@yourdomain.onmicrosoft.com        User              Key Vault Secrets Officer
                                      ServicePrincipal  Key Vault Secrets User</pre><p>The app identity's name may be blank or show as its ID in this list.</p>""",
 "check": "The app shows the key as loaded, the settings list now shows only the reference, and the vault has exactly two role assignments.",
 "manager": "\"Grace asked who can read the key. What's the answer now, and how would you prove it next quarter?\"",
 "evidence": [("shot", "block-5", "the settings showing only the reference, and the two role assignments")]},
{"title": "Rotate the Key Without Touching the Code", "short": "Rotate",
 "why": "The key hasn't changed since 2023, so it must be rotated. With a versionless reference, rotation is one command in the vault. The running app keeps its old value until App Service refreshes the reference (within 24 hours) or the app restarts, so you'll restart to make it immediate.",
 "do": """<ol>
<li>The SMS provider issues a new key. Store it as a new version:</li>
</ol>
<pre>az keyvault secret set --vault-name $KV --name sms-api-key --value sk_live_mkopo_K8M4R_v2b7 -o none
az keyvault secret list-versions --vault-name $KV --name sms-api-key \\
  --query "[].{created:attributes.created, enabled:attributes.enabled}" -o table</pre>
<ol start="2">
<li>Check the app before and after a restart:</li>
</ol>
<pre>curl -s https://$APP.azurewebsites.net/health; echo
az webapp restart -g $RG -n $APP
sleep 45; curl -s https://$APP.azurewebsites.net/health; echo</pre>""",
 "expected": """<pre>Created                    Enabled
-------------------------  ---------
2026-12-07T10:02:11+00:00  True
2026-12-07T10:31:47+00:00  True

{"status":"ok","smsKey":"loaded","key":"sk_live_…v1a3"}
{"status":"ok","smsKey":"loaded","key":"sk_live_…v2b7"}</pre>""",
 "check": "Two versions exist, and after the restart the app ends in <code>v2b7</code>, with no code change and no redeploy.",
 "extra": """<div class="info-card"><p>💡 <strong>Finish the rotation:</strong> once the app uses the new key, ask the provider to revoke the old one, then disable the old version: <code>az keyvault secret set-attributes --id &lt;old version id&gt; --enabled false</code>. Until the old key is revoked at the provider, rotation isn't complete.</p></div>""",
 "evidence": [("shot", "block-6", "the app's key ending changing from v1a3 to v2b7"),
              ("doc", "Block 6 - Rotation Runbook", "Write Mkopo's rotation runbook in five numbered steps, from \"request a new key\" to \"confirm the old key is revoked\".")]},
{"title": "Delete the Secret by Mistake, Then Recover It", "short": "Soft Delete",
 "why": "A tired engineer deletes the wrong secret on a Friday evening. Without soft delete, every reminder SMS would stop until someone found the key again. With it, the secret, and all its versions, can be recovered.",
 "do": """<ol>
<li>Delete the secret, then list deleted secrets:</li>
</ol>
<pre>az keyvault secret delete --vault-name $KV --name sms-api-key -o none
az keyvault secret list-deleted --vault-name $KV \\
  --query "[].{name:name, deleted:deletedDate, purgeAfter:scheduledPurgeDate}" -o table</pre>
<ol start="2">
<li>Recover it, and confirm both versions came back:</li>
</ol>
<pre>az keyvault secret recover --vault-name $KV --name sms-api-key -o none
sleep 15
az keyvault secret list-versions --vault-name $KV --name sms-api-key --query "length(@)"
az webapp restart -g $RG -n $APP; sleep 45; curl -s https://$APP.azurewebsites.net/health; echo</pre>""",
 "expected": """<pre>Name         Deleted                    PurgeAfter
-----------  -------------------------  -------------------------
sms-api-key  2026-12-07T10:40:02+00:00  2026-12-14T10:40:02+00:00

2
{"status":"ok","smsKey":"loaded","key":"sk_live_…v2b7"}</pre><p>The purge date is 7 days later because you set <code>--retention-days 7</code>. The default is 90.</p>""",
 "check": "The deleted secret appears with a purge date, and after recovery it has both versions and the app loads it again.",
 "extra": """<div class="info-card"><p>💡 <strong>Purge protection</strong> goes one step further: nobody, not even an Owner, can permanently delete a secret or vault before the retention period ends. It can't be turned off once on, which is why this lab leaves it off. A bank-grade production vault would turn it on.</p></div>""",
 "evidence": [("doc", "Block 7 - Purge Protection", "Would you enable purge protection for Mkopo's production vault? Give one benefit and one cost.")]},
],
"cost": {"rows": [
 ("App Service plan B1 (Linux)", "About 2 hours", "≈ $0.03–0.05"),
 ("Key Vault (Standard) secret operations", "A few dozen operations", "&lt; $0.01"),
 ("Managed identity and role assignments", "", "$0.00"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.05–0.20</strong>")],
 "note": "Key Vault Standard charges per 10,000 operations (a few US cents), with no monthly fee per secret for ordinary secrets. Mkopo's audit finding put a bank partnership at risk; a leaked SMS key could let fraudsters send fake \"repayment\" messages in Mkopo's name.",
 "prompt": "Mkopo's app reads the key at each restart and at most once a day otherwise. Estimate the yearly Key Vault cost for one secret read by 4 app instances. Compare it with the risk the auditor described."},
"debrief": [
 "Key Vault references are resolved at start-up. What would happen to Mkopo's SMS reminders if the vault was unreachable while the app restarted? How would the Block 1 app design help?",
 "Grace wants proof of who read the key. Which Key Vault diagnostic log category would you send to Log Analytics (Lab 9), and what would your KQL query look for?",
 "The app uses a system-assigned identity. When would Mkopo prefer a user-assigned managed identity instead?",
 "Developers still need the key to test locally. How would you give them access without putting the production key on their laptops?",
],
"brief": "Write 3–4 sentences for Daniel to send to the bank's auditor: what changed, who can now read the key, how it's rotated, and what protects against accidental deletion.",
"arch_so_far": """Azure Lab 7: Load Balancer → scale set (survives server failure)
Azure Lab 8: Recovery Services vault (survives data destruction)
Azure Lab 9: Monitor → alerts → on-call (problems are noticed)
Azure Lab 10: App Service ─ managed identity ─▶ Key Vault (RBAC, versions, soft delete)
                                              secrets never in settings or code""",
"learned": "Secrets management · Azure Key Vault · Azure RBAC vs access policies · control plane vs data plane · Key Vault Secrets User and Secrets Officer · least privilege · role assignment scope and propagation · system-assigned managed identities · Key Vault references in App Service · versionless references and refresh · secret versions and rotation · revoking old keys · soft delete and recovery · purge protection · audit trails",
"write_before": ("Daniel's Response to Finding 4", "In under 150 words, write the response Mkopo sends to the auditor: what was done, how it was tested, and what remains.", "the old key was visible for over two years and may already have been copied, so it must be revoked at the SMS provider, not just replaced. Read access is now limited to the app's identity, but owners can still grant themselves access: role changes should be reviewed and Key Vault audit logs kept."),
"stretch": ("Turn On the Audit Trail and Check Defender", """<p>Create a diagnostic setting on the vault that sends the <strong>AuditEvent</strong> category to a Log Analytics workspace (reuse Lab 9's commands, with <code>--resource $KVID</code>). Restart the app, wait 10 minutes and run <code>AzureDiagnostics | where ResourceProvider == \"MICROSOFT.KEYVAULT\" and OperationName == \"SecretGet\" | project TimeGenerated, CallerIPAddress, identity_claim_oid_g</code>. The object ID should match <code>$APPPID</code>. Then open <strong>Microsoft Defender for Cloud → Recommendations</strong> and filter by your vault; new resources can take up to 24 hours to be assessed.</p>"""),
"cleanup": ([
 "Delete the resource group (web app, plan, vault and role assignments): <code>az group delete --name $RG --yes</code>",
 "The vault is now soft-deleted, which reserves its name. Purge it: <code>az keyvault purge --name $KV --location $LOC</code>",
 "Remove the local copy if you like: <code>rm -rf ~/mkopo</code>",
], "<code>az keyvault list-deleted --query \"[?name=='$KV']\" -o tsv</code> and <code>az group exists --name rg-mkopo-secrets</code> print nothing and <code>false</code>.",
 "Purging is only possible because purge protection was off. With it on, the vault would stay soft-deleted for its full retention period."),
"next": ("You've Finished the Azure Foundational Track", "You've built networks, highly available compute, backups, monitoring and secrets management, the five things every production Azure workload needs. The Azure Intermediate pathway goes deeper: infrastructure as code, private networking and governance at scale.", "pathways.html#intermediate", "Explore the Intermediate Pathway →"),
}
