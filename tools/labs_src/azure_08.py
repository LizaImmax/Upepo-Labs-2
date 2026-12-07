LAB = {
"provider": "azure", "num": 8,
"title": "The Retailer's Lost Weekend",
"description": "A scenario-based Azure lab: Recovery Services vaults, backup policies, on-demand backups, a simulated ransomware attack and restoring a VM, plus RPO, RTO and soft delete, for a supermarket chain.",
"eyebrow": "Foundational • Microsoft Azure • Backup &amp; Recovery",
"hero": "A supermarket chain's sales server is hit by ransomware on a Saturday night, and the only copy of the weekend's takings is on that server. Protect a VM with Azure Backup, attack it on purpose, and restore it as a new machine while the damaged one is kept for the investigators.",
"maps_to": "AZ-900 Domain 2 (Azure Architecture &amp; Services: backup and disaster recovery) and AZ-104 (monitor and maintain Azure resources: back up and restore VMs)",
"time": "120–150 Minutes (including waiting for the first backup)", "cost_meta": "~$0.10–0.40 if cleaned up the same day", "level": "Foundational",
"builds_on": "Azure Lab 7 (scale sets). Lab 7 survived servers failing. Today's problem is different: the server is fine, the data is destroyed, and every copy of a bad change is just as bad.",
"prep": [
 "Your Azure free account with Cloud Shell (Bash)",
 "About 2.5 hours, although around 40 minutes of it is waiting for the first backup. The page tells you what to read while you wait",
 "A way to take screenshots",
 "The clean-up section open in a second tab: backups are deliberately hard to delete, and this lab teaches you the steps",
],
"before_start": ("Set Your Variables", """<pre>RG=rg-dukabora-recovery
LOC=southafricanorth            # the vault must be in the same region as the VM
VAULT=rsv-dukabora-$RANDOM
VM=vm-sales
echo "Vault name: $VAULT"
az group create --name $RG --location $LOC --tags client=dukabora -o none</pre>
<div class="success-card">✅ Check: the vault name prints with a random number. Write it down: if Cloud Shell times out, you'll set <code>VAULT</code> again by hand.</div>"""),
"context": ("Redundancy Is Not a Backup", [
 "Labs 6 and 7 made systems survive hardware failure: more servers, more zones. None of that helps when the data itself is damaged. If ransomware encrypts a database, or someone runs the wrong delete, every redundant copy faithfully receives the damage within seconds.",
 "A backup is a copy taken at a point in time and stored separately, so you can go back to before the damage. Two numbers describe every backup plan: the <strong>recovery point objective (RPO)</strong>, meaning how much recent data you can afford to lose, and the <strong>recovery time objective (RTO)</strong>, meaning how long you can afford to be down while you restore.",
]),
"scenario": ("Monday Morning at Duka Bora", [
 "Duka Bora runs eleven supermarkets across Nakuru and Naivasha. Every till sends its sales to one server in Azure, which produces the daily takings report that the finance team reconciles with the bank every Monday.",
 "On a Saturday night, an attacker used a reused password to sign in to the server and encrypted every sales file. A note demanded payment in cryptocurrency. On Monday, the finance director, Mercy Wanjiru, found two days of sales she couldn't prove and a bank reconciliation she couldn't finish.",
 "Mercy's questions are blunt: <em>\"Can we get Friday night back without paying? How much would we lose if it happened again tomorrow? And how long would we be closed for?\"</em> She wants a tested answer, not a promise.",
]),
"mission": ("Back Up, Attack, Restore, Prove", "Protect Duka Bora's sales server with Azure Backup, take a backup, simulate the ransomware attack, restore the server as a new VM from the clean recovery point while the attacked one is kept as evidence, and measure the actual RPO and RTO so Mercy gets numbers instead of reassurance."),
"decide": [
 "Why don't the redundancy designs from Labs 6 and 7 protect against ransomware?",
 "What is the difference between RPO and RTO, and which one does a backup schedule control?",
 "Where should backups live so that an attacker who controls the server can't delete them too?",
 "When you restore, should you overwrite the attacked server or create a new one, and why?",
],
"services": ("Azure Backup", [
 "<strong>Recovery Services vault</strong>: a storage container, managed by Azure and separate from your VMs, that holds backup copies and the policies that create them.",
 "<strong>Backup policy</strong>: when backups run and how long each copy is kept. Every new vault includes <code>DefaultPolicy</code>: daily, kept for 30 days.",
 "<strong>Recovery point</strong>: one restorable copy from a point in time.",
 "<strong>Instant restore snapshot</strong>: the first stage of each backup, a disk snapshot kept for a few days for fast restores, before the data is copied into the vault.",
 "<strong>Soft delete</strong>: deleted backup data is kept for 14 more days, so an attacker (or a mistake) can't destroy your backups in one click.",
 "<strong>Azure Site Recovery</strong>: a different service that continuously replicates whole VMs to another region for disaster recovery. You won't build it today, but you'll compare it with backup.",
], "AWS: Recovery Services vault ≈ AWS Backup vault, backup policy ≈ backup plan, soft delete ≈ vault lock / retention. Google Cloud: Backup and DR service, or scheduled disk snapshots."),
"glossary": [
 "<strong>RPO (recovery point objective)</strong>: the maximum amount of data, measured in time, you're willing to lose. Daily backups mean an RPO of up to 24 hours",
 "<strong>RTO (recovery time objective)</strong>: the maximum time you're willing to be down while you recover",
 "<strong>Ransomware</strong>: malicious software that encrypts your files and demands payment for the key",
 "<strong>Storage redundancy (LRS/GRS)</strong>: whether the vault keeps its copies in one region (locally redundant) or also in a paired region (geo-redundant). It can only be changed before you protect anything",
 "<strong>Restore as new VM</strong>: creating a separate virtual machine from a recovery point, leaving the original untouched",
 "<strong>Staging location</strong>: a storage account the restore uses temporarily while it builds the new disks",
 "<strong>Forensics</strong>: investigating an attack. Keeping the attacked machine preserves the evidence",
 "<strong>3-2-1 rule</strong>: three copies of your data, on two kinds of storage, with one copy kept somewhere else",
],
"architecture": """ vm-sales (the tills report here)            Recovery Services vault  rsv-dukabora-NNNN
   └─ /srv/sales/*.csv  ── daily backup ───▶    ├─ DefaultPolicy (daily, keep 30 days)
                                                ├─ recovery point: snapshot tier (fast)
   🔒 Saturday: ransomware encrypts files        └─ recovery point: vault tier (separate, soft-delete protected)
                                                          │
                                restore as new VM ◀───────┘
                                   vm-sales-restored  ── verify takings ──▶ Mercy's reconciliation
   vm-sales (attacked) kept switched off for the investigators""",
"before_build": ("RPO, RTO and the 3-2-1 Rule", """<table>
<thead><tr><th>Question Mercy asks</th><th>Name</th><th>What controls it</th></tr></thead>
<tbody>
<tr><td>How much would we lose?</td><td>RPO</td><td>How often you back up (or replicate)</td></tr>
<tr><td>How long would we be closed?</td><td>RTO</td><td>How fast you can restore and switch over, and whether you've practised</td></tr>
<tr><td>Could the attacker delete the backups too?</td><td>Isolation</td><td>A separate vault, separate permissions, soft delete and immutability</td></tr>
</tbody>
</table>
<div class="info-card"><p><strong>The key insight:</strong> a backup you've never restored is a hope, not a plan. Today's real deliverable is the restore, and the measured time it took.</p></div>""",
 "Duka Bora's tills upload sales every 15 minutes. If the server is backed up once a day at 10pm and ransomware strikes at 9pm, how many hours of sales could be lost? What would you need to change to lose less?"),
"blocks": [
{"title": "Build the Sales Server and Its Data", "short": "Sales Server",
 "why": "You need something worth protecting. You'll create a small Linux VM with no public IP (Lab 6's lesson) and write a weekend of fictional till files to it, plus a checksum file so you can prove later that the restored data is exactly right.",
 "do": """<ol>
<li>Create the VM (2–3 minutes):</li>
</ol>
<pre>az vm create -g $RG --name $VM --location $LOC --image Ubuntu2204 --size Standard_B1s \\
  --admin-username azureuser --generate-ssh-keys --public-ip-address "" --nsg "" -o none</pre>
<ol start="2">
<li>Write the weekend's sales files and a checksum of each one:</li>
</ol>
<pre>az vm run-command invoke -g $RG -n $VM --command-id RunShellScript --scripts '
mkdir -p /srv/sales
for shop in nakuru-west nakuru-cbd naivasha-town; do
  for day in fri sat; do
    printf "till,receipt,amount_kes\\n" &gt; /srv/sales/$shop-$day.csv
    for i in $(seq 1 40); do echo "T$((i%4+1)),R$day$i,$(( (i*137)%2500 + 120 ))" &gt;&gt; /srv/sales/$shop-$day.csv; done
  done
done
cd /srv/sales &amp;&amp; sha256sum *.csv &gt; /srv/CHECKSUMS
ls /srv/sales; wc -l /srv/CHECKSUMS' --query "value[0].message" -o tsv</pre>""",
 "expected": """<pre>[stdout]
naivasha-town-fri.csv  nakuru-cbd-fri.csv  nakuru-west-fri.csv
naivasha-town-sat.csv  nakuru-cbd-sat.csv  nakuru-west-sat.csv
6 /srv/CHECKSUMS</pre>""",
 "check": "Six sales files and a checksum file with six lines.",
 "evidence": [("doc", "Block 1 - Why Checksums?", "The checksum file records a fingerprint of each sales file. How will that help you prove to Mercy that the restored files weren't altered?")]},
{"title": "Create the Vault and Choose Where Copies Live", "short": "Vault",
 "why": "The vault is separate from the server, so whoever controls the server doesn't automatically control the backups. Storage redundancy must be chosen before anything is protected: afterwards it's locked. For a lab you'll choose locally redundant (LRS) to keep costs down; for Duka Bora's real data you'd weigh geo-redundant.",
 "do": """<ol>
<li>Create the vault and set its redundancy:</li>
</ol>
<pre>az backup vault create -g $RG --name $VAULT --location $LOC -o none
az backup vault backup-properties set -g $RG --name $VAULT --backup-storage-redundancy LocallyRedundant -o none
az backup vault backup-properties show -g $RG --name $VAULT -o yaml | grep -iE "storageModelType|softDeleteFeatureState"</pre>
<ol start="2">
<li>Read the default policy the vault came with:</li>
</ol>
<pre>az backup policy show -g $RG --vault-name $VAULT --name DefaultPolicy \\
  --query "{schedule:properties.schedulePolicy.scheduleRunFrequency, time:properties.schedulePolicy.scheduleRunTimes[0], keepDays:properties.retentionPolicy.dailySchedule.retentionDuration.count, snapshotDays:properties.instantRpRetentionRangeInDays}" -o table</pre>""",
 "expected": """<pre>  softDeleteFeatureState: Enabled
  storageModelType: LocallyRedundant

Schedule    Time                  KeepDays    SnapshotDays
----------  --------------------  ----------  --------------
Daily       2026-12-07T19:30:00Z  30          2</pre><p>The time of day differs by vault. Soft delete may show as <code>Enabled</code> or <code>AlwaysON</code>, and the lines may appear in a different order.</p>""",
 "check": "The vault shows LocallyRedundant storage and soft delete enabled, and DefaultPolicy runs daily with 30 days' retention.",
 "evidence": [("doc", "Block 2 - Mercy's RPO", "With DefaultPolicy, what is Duka Bora's worst-case RPO? Would you recommend a different policy for sales data, and what would it cost them in storage?")]},
{"title": "Protect the Server and Take a Backup Now", "short": "Backup Now",
 "why": "Enabling protection schedules future backups, but the first scheduled one might be hours away. An on-demand backup gives you a clean recovery point right now, before the attack. In real life, you'd also take one before every risky change.",
 "do": """<ol>
<li>Enable protection with the default policy (1–2 minutes):</li>
</ol>
<pre>az backup protection enable-for-vm -g $RG --vault-name $VAULT --vm $VM --policy-name DefaultPolicy -o none</pre>
<ol start="2">
<li>Start an on-demand backup kept for 30 days:</li>
</ol>
<pre>az backup protection backup-now -g $RG --vault-name $VAULT \\
  --container-name $VM --item-name $VM --backup-management-type AzureIaasVM \\
  --retain-until $(date -d '+30 days' +%d-%m-%Y) -o none
az backup job list -g $RG --vault-name $VAULT \\
  --query "[].{op:properties.operation, status:properties.status, start:properties.startTime}" -o table</pre>
<ol start="3">
<li>In the portal: vault → <strong>Backup items → Azure Virtual Machine → vm-sales</strong>. Watch the job move through <em>Take Snapshot</em> and then <em>Transfer data to vault</em>. The first backup copies the whole disk and often takes 30–60 minutes. <strong>While you wait</strong>, answer the debrief questions and read Block 7.</li>
</ol>""",
 "expected": """<pre>Op               Status      Start
---------------  ----------  --------------------------------
Backup           InProgress  2026-12-07T09:14:22.511904+00:00
ConfigureBackup  Completed   2026-12-07T09:12:03.004182+00:00</pre>""",
 "check": "A ConfigureBackup job has completed and a Backup job is in progress.",
 "extra": """<div class="info-card"><p>💡 <strong>You don't have to wait for the whole job.</strong> Once the <em>Take Snapshot</em> sub-task completes (usually 5–15 minutes), a recovery point exists in the snapshot tier and you can carry on to Block 4. Check with <code>az backup recoverypoint list -g $RG --vault-name $VAULT --container-name $VM --item-name $VM --backup-management-type AzureIaasVM --query "[].{name:name, time:properties.recoveryPointTime, tier:properties.recoveryPointTierDetails[0].type}" -o table</code>. One row means you're ready.</p></div>""",
 "evidence": [("shot", "block-3", "the backup job in progress, or the recovery point list showing one row")]},
{"title": "Saturday Night: Simulate the Ransomware Attack", "short": "The Attack",
 "why": "To prove the backup works, you need real damage. This harmless simulation does what ransomware does: it scrambles every sales file so it can't be read, deletes the originals, and leaves a note. Nothing leaves the VM, and it only touches the lab's fictional files.",
 "do": """<ol>
<li>Run the simulated attack (wait until Block 3's recovery point exists first):</li>
</ol>
<pre>az vm run-command invoke -g $RG -n $VM --command-id RunShellScript --scripts '
cd /srv/sales
for f in *.csv; do base64 "$f" | rev &gt; "$f.locked" &amp;&amp; rm "$f"; done
echo "Your files are encrypted. Pay 2 BTC to recover them." &gt; /srv/sales/README-RECOVER.txt
ls /srv/sales; head -c 60 nakuru-cbd-sat.csv.locked; echo' --query "value[0].message" -o tsv</pre>
<ol start="2">
<li>Confirm the damage: the checksums no longer match anything:</li>
</ol>
<pre>az vm run-command invoke -g $RG -n $VM --command-id RunShellScript \\
  --scripts "cd /srv/sales &amp;&amp; sha256sum -c /srv/CHECKSUMS 2&gt;&amp;1 | tail -3" --query "value[0].message" -o tsv</pre>""",
 "expected": """<pre>naivasha-town-fri.csv.locked  ...  nakuru-west-sat.csv.locked  README-RECOVER.txt
(a line of scrambled characters)

sha256sum: nakuru-west-sat.csv: No such file or directory
nakuru-west-sat.csv: FAILED open or read
sha256sum: WARNING: 6 listed files could not be read</pre>""",
 "check": "Every sales file is replaced by an unreadable <code>.locked</code> file and the checksum check fails for all six.",
 "manager": "\"The attacker had full control of that server. Why couldn't they just delete the backups as well?\"",
 "evidence": [("shot", "block-4", "the .locked files and the failed checksum check")]},
{"title": "Contain First: Keep the Attacked Server as Evidence", "short": "Contain",
 "why": "The instinct is to restore over the top of the attacked server as fast as possible. A professional response contains first: stop the machine so the attacker loses their foothold, and keep its disk for the investigators who need to learn how the attacker got in. Otherwise you restore straight back into the same open door.",
 "do": """<ol>
<li>Stop and deallocate the attacked server (its disk is kept):</li>
</ol>
<pre>az vm deallocate -g $RG -n $VM
az vm update -g $RG -n $VM --set tags.status=compromised-do-not-delete -o none
az vm get-instance-view -g $RG -n $VM --query "instanceView.statuses[1].displayStatus" -o tsv</pre>""",
 "expected": "<pre>VM deallocated</pre>",
 "check": "vm-sales is deallocated and tagged as compromised.",
 "evidence": [("doc", "Block 5 - Contain Before You Restore", "List two things the investigators could learn from the attacked server's disk, and one reason restoring over it would be a mistake.")]},
{"title": "Restore as a New VM From the Clean Recovery Point", "short": "Restore",
 "why": "You'll restore the pre-attack recovery point as a brand-new VM. The portal is the clearest way to do this the first time: it shows exactly what you're choosing. Start a timer when you click <em>Restore</em>: you're measuring Duka Bora's real RTO.",
 "do": """<ol>
<li>The restore needs a temporary staging storage account in the same region:</li>
</ol>
<pre>STAGE=stdukastage$RANDOM
az storage account create -g $RG -n $STAGE -l $LOC --sku Standard_LRS -o none
echo "Staging account: $STAGE"</pre>
<ol start="2">
<li>In the portal: vault → <strong>Backup items → Azure Virtual Machine → vm-sales → Restore VM</strong>.</li>
<li>Pick the recovery point from Block 3 (before the attack). Choose <strong>Create new</strong> → <strong>Restore Type: Create new virtual machine</strong>. Name: <code>vm-sales-restored</code>. Resource group: <code>rg-dukabora-recovery</code>. Virtual network and subnet: the ones created with vm-sales (<code>vm-salesVNET</code>, <code>vm-salesSubnet</code>). Staging location: your <code>stdukastage…</code> account.</li>
<li>Click <strong>Restore</strong> and note the time. Follow progress:</li>
</ol>
<pre>az backup job list -g $RG --vault-name $VAULT \\
  --query "[?properties.operation=='Restore'].{status:properties.status, duration:properties.duration}" -o table</pre>""",
 "expected": "<p>A Restore job that completes in roughly 10–25 minutes from a snapshot-tier point (longer from the vault tier). A new VM, <code>vm-sales-restored</code>, appears in the resource group.</p>",
 "check": "The Restore job shows Completed and vm-sales-restored is running.",
 "extra": """<div class="info-card"><p>💡 <strong>Snapshot tier vs vault tier:</strong> restoring from the instant restore snapshot is faster because the data hasn't left the region's disk storage. The vault-tier copy is slower to restore but is the one that survives if the snapshots are deleted. That trade-off is RTO against isolation.</p></div>""",
 "evidence": [("shot", "block-6", "the completed Restore job and its duration")]},
{"title": "Prove the Takings Are Back, Byte for Byte", "short": "Verify",
 "why": "\"The VM booted\" isn't the same as \"the data is right\". The checksum file you made in Block 1 lets you prove that every sales file is exactly what the tills sent, which is what Mercy's auditors will ask for.",
 "do": """<ol>
<li>Check the restored server's files against the checksums:</li>
</ol>
<pre>az vm run-command invoke -g $RG -n vm-sales-restored --command-id RunShellScript \\
  --scripts "ls /srv/sales; cd /srv/sales &amp;&amp; sha256sum -c /srv/CHECKSUMS; awk -F, 'NR&gt;1{s+=\\$3} END{print \\"Total KES:\\", s}' /srv/sales/*-sat.csv" \\
  --query "value[0].message" -o tsv</pre>
<ol start="2">
<li>Write down your measured RTO: the time from clicking Restore to this check passing.</li>
</ol>""",
 "expected": """<pre>[stdout]
naivasha-town-fri.csv  nakuru-cbd-fri.csv  nakuru-west-fri.csv
naivasha-town-sat.csv  nakuru-cbd-sat.csv  nakuru-west-sat.csv
naivasha-town-fri.csv: OK
...
nakuru-west-sat.csv: OK
Total KES: 156420</pre><p>The total is the sum of Saturday's fictional receipts across the three shops. Six <code>OK</code> lines are what matter.</p>""",
 "check": "All six files report <code>OK</code> and no <code>.locked</code> files or ransom note exist on the restored server.",
 "evidence": [("shot", "block-7", "six OK lines on vm-sales-restored"),
              ("doc", "Block 7 - Measured RPO and RTO", "Record your real numbers: when was the recovery point taken (RPO), and how long did restore plus verification take (RTO)? Are they good enough for a supermarket?")]},
{"title": "The Debug Moment: Why You Can't Just Delete Backups", "short": "Debug: Soft Delete",
 "why": "An attacker with your admin password will try to delete your backups before encrypting anything. You'll play the attacker: stop protection and delete the backup data, and see what soft delete does about it. Then you'll undo it, as Duka Bora's administrator would.",
 "do": """<ol>
<li>As \"the attacker\", stop protection and delete the backup data:</li>
</ol>
<pre>az backup protection disable -g $RG --vault-name $VAULT --container-name $VM --item-name $VM \\
  --backup-management-type AzureIaasVM --delete-backup-data true --yes -o none
az backup item list -g $RG --vault-name $VAULT \\
  --query "[].{item:properties.friendlyName, state:properties.protectionState, deleted:properties.isScheduledForDeferredDelete}" -o table</pre>
<ol start="2">
<li>The data isn't gone. As the administrator, undelete it:</li>
</ol>
<pre>az backup protection undelete -g $RG --vault-name $VAULT --container-name $VM --item-name $VM \\
  --backup-management-type AzureIaasVM -o none
az backup item list -g $RG --vault-name $VAULT --query "[].{item:properties.friendlyName, state:properties.protectionState}" -o table</pre>""",
 "expected": """<pre>Item      State          Deleted
--------  -------------  ---------
vm-sales  ProtectionStopped  True

Item      State
--------  -----------------
vm-sales  ProtectionStopped</pre><p>The item is marked for deferred deletion and kept for 14 days, then restored by undelete. Its recovery points are intact. Column widths may differ.</p>""",
 "check": "The item showed <code>Deleted True</code> and then came back after undelete.",
 "extra": """<div class="info-card"><p>💡 <strong>Defence in depth:</strong> soft delete stops a fast deletion, but an attacker with enough rights could disable soft delete first. Production vaults add <em>multi-user authorisation</em> (a second person must approve risky changes), <em>immutability</em>, and backup admins who are different people from server admins.</p></div>""",
 "evidence": [("doc", "Block 8 - The Attacker's Playbook", "Answer the manager's question from Block 4 in two or three sentences, using what you just saw.")]},
],
"cost": {"rows": [
 ("2 × B1s VMs", "About 2.5 hours (free-account hours)", "$0.00–0.05"),
 ("Azure Backup protected instance", "One VM under 50 GB for a few hours", "≈ $0.02"),
 ("Backup storage (LRS) and snapshots", "A few GB for a few hours", "&lt; $0.05"),
 ("Staging storage account", "Temporary restore data", "&lt; $0.02"),
 ("<strong>Total</strong>", "", "<strong>≈ $0.10–0.40</strong>")],
 "note": "Protecting one VM under 50 GB costs about $5 a month plus backup storage, roughly $10–15 a month for a small server. Duka Bora lost two days of takings, a weekend of staff time and an audit headache, and nearly paid a ransom with no guarantee of a key. Check the Azure pricing calculator for your region.",
 "prompt": "Estimate a month of backup for Duka Bora's server (one VM, 64 GB disk, daily backups kept 30 days, LRS) in your region. Then compare GRS. Is the extra cost worth it for sales records?"},
"debrief": [
 "Azure Site Recovery replicates a VM to another region every few minutes. Why would replication alone not have saved Duka Bora from ransomware, and why might they want both Site Recovery and backup?",
 "Mercy wants an RPO of 1 hour for sales. A VM backup policy can run at most every few hours (Enhanced policy). What else could lower the RPO: think about where the tills' data could also land.",
 "Who at Duka Bora should be allowed to delete backups? Write the rule as you'd put it in their IT policy.",
 "The attacker came in with a reused password. Which earlier labs give you the controls that would have stopped the attack before backup was needed?",
],
"brief": "Write 3–4 sentences for Mercy and the board: how much data the business could lose now, how long recovery took in the test, what the protection costs per month, and the one decision they still need to make.",
"arch_so_far": """Azure Lab 6: segmented VNets ⇄ peering
Azure Lab 7: Load Balancer → scale set across zones (survives server failure)
Azure Lab 8: vm-sales ── daily backup ──▶ Recovery Services vault (soft delete)
                                         └── restore as new VM (survives data destruction)""",
"learned": "Redundancy vs backup · RPO and RTO · 3-2-1 rule · Recovery Services vaults · storage redundancy (LRS/GRS, set before protection) · backup policies and retention · on-demand backup · snapshot tier vs vault tier · simulated ransomware · contain before restore · restore as new VM with a staging account · checksum verification · soft delete and undelete · multi-user authorisation and immutability · Azure Site Recovery vs Azure Backup",
"write_before": ("Mercy's Recovery Report", "In under 150 words, tell Mercy what you tested, your measured RPO and RTO, and what you recommend next.", "this test restored one server from a backup taken minutes earlier. The real worst case depends on the backup schedule, and the restore time will grow with the size of the data. Recovery must be rehearsed regularly, and the way the attacker got in must be fixed, or the restored server will be attacked again."),
"stretch": ("Restore a Single File Instead of a Whole Server", """<p>Most recoveries are one deleted file, not a whole server. In the portal, open the backup item → <strong>File Recovery</strong>, pick the recovery point and download the script. Run it on a Linux machine you control (for example a temporary VM in the same VNet) to mount the backup as a drive, copy one CSV back, then <strong>Unmount Disks</strong> in the portal. Compare the time with a full VM restore.</p>"""),
"cleanup": ([
 "Turn off soft delete so the lab's backup data can be removed today (if it shows <code>AlwaysON</code>, it can't be turned off: the data then expires after 14 days at a few cents' cost): <code>az backup vault backup-properties set -g $RG --name $VAULT --soft-delete-feature-state Disable</code>",
 "Stop protection and delete the backup data: <code>az backup protection disable -g $RG --vault-name $VAULT --container-name $VM --item-name $VM --backup-management-type AzureIaasVM --delete-backup-data true --yes</code>. If the item is still marked as soft-deleted from Block 8, run <code>az backup protection undelete</code> (Block 8) first, then this command again",
 "Delete the vault: <code>az backup vault delete -g $RG --name $VAULT --yes</code>",
 "Delete the resource group (both VMs, disks, network, staging account): <code>az group delete --name $RG --yes --no-wait</code>",
 "Azure Backup keeps instant-restore snapshots in its own resource group named like <code>AzureBackupRG_southafricanorth_1</code>. Find it with <code>az group list --query \"[?starts_with(name,'AzureBackupRG')].name\" -o tsv</code> and delete it with <code>az group delete --name &lt;that name&gt; --yes</code>",
], "<code>az group list --query \"[?contains(name,'dukabora') || starts_with(name,'AzureBackupRG')].name\" -o tsv</code> prints nothing.",
 "If the vault refuses to delete, the error names what's still inside it. The most common cause is a soft-deleted backup item: undelete it, disable soft delete, stop protection with delete data, then delete the vault again. This is the protection you tested in Block 8, working as designed."),
"next": ("Azure Lab 9: The Fintech's Silent Failures", "You can now survive failures and recover from attacks, but only if someone notices. In Azure Lab 9, a payments startup's API quietly fails one request in five and nobody knows for days. You'll send its logs to Log Analytics, query them with KQL, and build an alert that wakes the right person.", "azure-lab-9.html", "Continue To Azure Lab 9 →"),
}
